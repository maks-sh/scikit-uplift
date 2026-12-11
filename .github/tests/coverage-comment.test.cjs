const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const { execFileSync } = require('node:child_process');

const workflow = fs.readFileSync(path.join(__dirname, '../workflows/coverage-comment.yml'), 'utf8');
const producer = fs.readFileSync(path.join(__dirname, '../workflows/ci-test.yml'), 'utf8');
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;

// Execute the actual embedded scripts, with GitHub and the downloaded files mocked.
function block(source, step, key) {
  const lines = source.split('\n');
  const start = lines.findIndex(line => line.trim() === `- name: ${step}`);
  assert(start >= 0, step);
  const offset = lines.slice(start).findIndex(line => line.trim() === `${key}: |`);
  assert(offset >= 0, `${step}: ${key}`);
  const first = start + offset + 1;
  const indent = lines[first].match(/^ */)[0].length;
  const result = [];
  for (const line of lines.slice(first)) {
    if (line.trim() && !line.startsWith(' '.repeat(indent))) break;
    result.push(line.slice(indent));
  }
  return result.join('\n');
}
const select = new AsyncFunction('context', 'github', 'core', block(workflow, 'Find the associated PR and its test report', 'script'));
const bind = new AsyncFunction('context', 'github', 'core', 'require', block(workflow, 'Verify the tested revision', 'script'));
const publish = new AsyncFunction('context', 'github', 'core', 'process', block(workflow, 'Create or update the PR coverage comment', 'script'));
const sha = digit => digit.repeat(40);

function fixture() {
  const source = {
    number: 10,
    head: { sha: sha('a'), ref: 'feature/shared', repo: { id: 71 } },
    base: { sha: sha('b'), ref: 'dev', repo: { id: 72 } },
  };
  const run = {
    id: 1234, run_attempt: 2, head_sha: source.head.sha,
    head_branch: source.head.ref, head_repository: { id: 71 },
    pull_requests: [source],
  };
  const report = {
    version: 1, run_id: run.id, run_attempt: run.run_attempt,
    pr_number: 10, head_sha: source.head.sha, base_ref: 'dev',
    base_sha: source.base.sha, merge_sha: sha('c'),
  };
  const pr = {
    ...structuredClone(source), state: 'open', merge_commit_sha: report.merge_sha,
  };
  pr.base.repo.full_name = 'maks-sh/scikit-uplift';
  return {
    run, report, pr, comments: [],
    artifacts: [{ name: 'pytest-reports', expired: false, id: 9876 }],
    env: { COVERAGE: '93.5', TESTS: '475', FAILURES: '0', ERRORS: '0', SKIPPED: '0' },
  };
}
function harness(f) {
  const outputs = {}, writes = [], queries = [];
  const endpoints = { artifacts: Symbol('artifacts'), comments: Symbol('comments') };
  const github = {
    rest: {
      actions: { listWorkflowRunArtifacts: endpoints.artifacts },
      pulls: { get: async params => {
        queries.push(params);
        return { data: f.pr };
      } },
      issues: {
        listComments: endpoints.comments,
        createComment: async params => {
          f.beforeWrite?.();
          writes.push({ kind: 'create', ...params });
        },
        updateComment: async params => {
          f.beforeWrite?.();
          writes.push({ kind: 'update', ...params });
        },
      },
    },
    paginate: async (endpoint, params) => {
      queries.push(params);
      return endpoint === endpoints.artifacts ? f.artifacts : f.comments;
    },
  };
  const context = { repo: { owner: 'maks-sh', repo: 'scikit-uplift' }, payload: { workflow_run: f.run } };
  const core = { info() {}, setOutput: (key, value) => { outputs[key] = value; } };
  const requireFile = name => {
    assert.equal(name, 'node:fs');
    return {
      lstatSync: () => {
        if (f.missing) throw new Error('Missing context');
        return { isFile: () => !f.symlink, size: f.size || 512 };
      },
      readFileSync: () => f.json === undefined ? JSON.stringify(f.report) : f.json,
    };
  };
  return {
    outputs, writes, queries,
    select: () => select(context, github, core),
    bind: () => bind(context, github, core, requireFile),
    publish: () => publish(context, github, core, { env: { REPORT_BINDING: JSON.stringify(f.report), ...f.env } }),
  };
}

test('publishes for the associated current merge and labels all tested revisions', async () => {
  const f = fixture(), h = harness(f);
  await h.select();
  assert.equal(h.outputs['pr-number'], 10);
  assert.equal(h.outputs['artifact-id'], 9876);
  await h.bind();
  assert.deepEqual(JSON.parse(h.outputs.value), f.report);
  await h.publish();
  assert.equal(h.writes.length, 1);
  assert.equal(h.writes[0].kind, 'create');
  assert.equal(h.writes[0].issue_number, 10);
  for (const key of ['merge_sha', 'head_sha', 'base_sha']) assert(h.writes[0].body.includes(f.report[key]));
  assert(h.writes[0].body.includes('/actions/runs/1234/attempts/2'));
});

for (const kind of ['create', 'update']) {
  test(`labels a historical snapshot if the PR moves during comment ${kind}`, async () => {
    const f = fixture();
    if (kind === 'update') f.comments.push({
      id: 3, user: { login: 'github-actions[bot]' }, body: '<!-- scikit-uplift-coverage -->',
    });
    f.beforeWrite = () => { f.pr.head.sha = sha('d'); f.pr.merge_commit_sha = sha('e'); };
    const h = harness(f);
    await h.publish();
    assert.equal(h.writes.length, 1);
    assert.equal(h.writes[0].kind, kind);
    assert.equal(f.pr.head.sha, sha('d'));
    assert(h.writes[0].body.includes('## Test coverage snapshot'));
    assert(h.writes[0].body.includes('use required CI checks for its current status'));
    assert(h.writes[0].body.includes(f.report.merge_sha));
    assert(!h.writes[0].body.includes(f.pr.merge_commit_sha));
  });
}

test('does not guess a remaining open PR when a fork run has no association', async () => {
  const f = fixture();
  f.run.pull_requests = [];
  f.pr.number = 20;
  f.pr.base.ref = 'master';
  const h = harness(f);
  await h.select();
  await h.bind();
  await h.publish();
  assert.deepEqual(h.outputs, {});
  assert.equal(h.writes.length, 0);
});

test('does not guess among multiple associated PRs for the same fork branch', async () => {
  const f = fixture();
  f.run.pull_requests.push({ ...structuredClone(f.run.pull_requests[0]), number: 20 });
  const h = harness(f);
  await h.select();
  assert.deepEqual(h.outputs, {});
});

for (const [name, mutate] of [
  ['retargeted PR', f => { f.pr.base.ref = 'master'; }],
  ['advanced base', f => { f.pr.base.sha = sha('d'); }],
  ['recomputed merge', f => { f.pr.merge_commit_sha = sha('d'); }],
  ['unknown merge', f => { f.pr.merge_commit_sha = null; }],
  ['new head', f => { f.pr.head.sha = sha('d'); }],
  ['closed original PR', f => { f.pr.state = 'closed'; }],
  ['replaced head repository', f => { f.pr.head.repo.id = 99; }],
  ['different head branch', f => { f.pr.head.ref = 'feature/other'; }],
  ['different base repository', f => { f.pr.base.repo.full_name = 'someone/other'; }],
  ['replaced base repository', f => { f.pr.base.repo.id = 99; }],
  ['report from another run', f => { f.report.run_id++; }],
  ['report from another attempt', f => { f.report.run_attempt--; }],
  ['report from another PR', f => { f.report.pr_number++; }],
  ['report with wrong head', f => { f.report.head_sha = sha('d'); }],
  ['report with wrong base branch', f => { f.report.base_ref = 'master'; }],
  ['report with wrong base revision', f => { f.report.base_sha = sha('d'); }],
  ['missing merge revision', f => { delete f.report.merge_sha; }],
  ['unsafe merge revision', f => { f.report.merge_sha = 'bad`markdown'; }],
  ['unknown context format', f => { f.report.version++; }],
]) {
  test(`rejects ${name} both before parsing and before writing`, async () => {
    const f = fixture(); mutate(f);
    const h = harness(f);
    await h.bind();
    await h.publish();
    assert.equal(h.outputs.value, undefined);
    assert.equal(h.writes.length, 0);
  });
}

for (const [name, mutate] of [
  ['missing file', f => { f.missing = true; }],
  ['symlink', f => { f.symlink = true; }],
  ['oversized file', f => { f.size = 4097; }],
  ['invalid JSON', f => { f.json = '{'; }],
  ['null context', f => { f.json = 'null'; }],
  ['array context', f => { f.json = '[]'; }],
]) {
  test(`skips ${name}`, async () => {
    const f = fixture(); mutate(f);
    const h = harness(f);
    await h.bind();
    assert.equal(h.outputs.value, undefined);
  });
}

for (const [name, mutate] of [
  ['missing artifacts', f => { f.artifacts = []; }],
  ['expired artifact', f => { f.artifacts[0].expired = true; }],
  ['ambiguous artifacts', f => { f.artifacts.push({ ...f.artifacts[0], id: 9999 }); }],
  ['missing source repository', f => { f.run.head_repository = null; }],
  ['wrong associated head', f => { f.run.pull_requests[0].head.sha = sha('d'); }],
]) {
  test(`skips selection with ${name}`, async () => {
    const f = fixture(); mutate(f);
    const h = harness(f);
    await h.select();
    assert.deepEqual(h.outputs, {});
  });
}

for (const [key, value] of [
  ['COVERAGE', ''], ['COVERAGE', '101'], ['COVERAGE', '-1'], ['COVERAGE', '1\nmarkdown'],
  ['TESTS', ''], ['TESTS', '-1'], ['TESTS', '1.5'], ['TESTS', '9007199254740992'],
]) {
  test(`preserves the previous comment for invalid ${key}=${JSON.stringify(value)}`, async () => {
    const f = fixture(); f.env[key] = value;
    const h = harness(f);
    await h.publish();
    assert.equal(h.writes.length, 0);
  });
}

test('updates only an existing marked GitHub Actions comment across all comment pages', async () => {
  const f = fixture();
  const marker = '<!-- scikit-uplift-coverage -->';
  f.comments = [
    { id: 1, user: { login: 'someone' }, body: marker },
    { id: 2, user: { login: 'github-actions[bot]' }, body: 'unrelated' },
    { id: 3, user: { login: 'github-actions[bot]' }, body: `${marker}\nolder tested SHA` },
  ];
  const h = harness(f);
  await h.publish();
  assert.equal(h.writes.length, 1);
  assert.equal(h.writes[0].kind, 'update');
  assert.equal(h.writes[0].comment_id, 3);
});

test('writer remains safe if read-only job output is malformed', async () => {
  for (const report of [null, [], {}, { pr_number: '10' }]) {
    const f = fixture(); f.report = report;
    const h = harness(f);
    await h.publish();
    assert.equal(h.writes.length, 0);
  }
});

test('the report producer records the tested merge, not only the feature head', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'sklift-report-context-'));
  try {
    const f = fixture();
    const eventPath = path.join(dir, 'event.json');
    fs.writeFileSync(eventPath, JSON.stringify({ pull_request: f.pr }));
    const shell = block(producer, 'Record the tested PR revision', 'run');
    const python = shell.split("python - <<'PYTHON'\n")[1].split('\nPYTHON')[0];
    execFileSync(process.env.PYTHON || 'python3', ['-c', python], {
      cwd: dir,
      env: { ...process.env, GITHUB_EVENT_PATH: eventPath, GITHUB_RUN_ID: '1234', GITHUB_RUN_ATTEMPT: '2', GITHUB_SHA: f.report.merge_sha },
    });
    assert.deepEqual(JSON.parse(fs.readFileSync(path.join(dir, 'pytest-report-context.json'), 'utf8')), f.report);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});

test('only the publisher has write permission and it never consumes report files', () => {
  const reader = workflow.split('\n  report:\n')[1].split('\n  comment:\n')[0];
  const writer = workflow.split('\n  comment:\n')[1];
  assert(workflow.split('\njobs:\n')[0].includes('pull-requests: read'));
  assert(!reader.includes('pull-requests: write'));
  assert(writer.includes('pull-requests: write'));
  assert(!writer.includes('download-artifact'));
  assert(!writer.includes('pytest-coverage-comment@'));
  assert(!writer.includes('actions/checkout@'));
});
