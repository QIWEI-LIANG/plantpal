const assert = require('node:assert/strict')
const { readFileSync } = require('node:fs')
const path = require('node:path')
const test = require('node:test')
const { runInNewContext } = require('node:vm')

const source = readFileSync(path.join(__dirname, 'backend.cjs'), 'utf8')

function launch(args, env = {}) {
  let invocation
  runInNewContext(source, {
    __dirname,
    console,
    process: { argv: ['node', 'backend.cjs', ...args], platform: 'darwin', env, on() {} },
    require(name) {
      if (name === 'node:fs') return { existsSync: () => true }
      if (name === 'node:child_process') {
        return {
          spawn(python, argv, options) {
            invocation = { python, argv: Array.from(argv), env: { ...options.env } }
            return { on() {} }
          },
        }
      }
      return require(name)
    },
  })
  return invocation
}

test('recognition defaults to enabled CPU on loopback port 8000 without reload', () => {
  const child = launch(['--recognition'])
  assert.equal(child.python, path.join(__dirname, '..', 'backend', '.venv-recognition', 'bin', 'python'))
  assert.deepEqual(child.argv.slice(1), ['runserver', '127.0.0.1:8000', '--noreload'])
  assert.equal(child.env.PLANTPAL_RECOGNITION_ENABLED, 'true')
  assert.equal(child.env.PLANTPAL_RECOGNITION_DEVICE, 'cpu')
})

test('recognition honors explicit process overrides', () => {
  const child = launch(['--recognition'], {
    PLANTPAL_RECOGNITION_ENABLED: 'false',
    PLANTPAL_RECOGNITION_DEVICE: 'mps',
    PLANTPAL_RECOGNITION_PORT: '18000',
    PYTORCH_ENABLE_MPS_FALLBACK: '0',
  })
  assert.equal(child.env.PLANTPAL_RECOGNITION_ENABLED, 'false')
  assert.equal(child.env.PLANTPAL_RECOGNITION_DEVICE, 'mps')
  assert.equal(child.env.PYTORCH_ENABLE_MPS_FALLBACK, '0')
  assert.equal(child.argv[2], '127.0.0.1:18000')
})

test('baseline uses its original environment and Django settings defaults', () => {
  const child = launch(['runserver', '127.0.0.1:8000'])
  assert.equal(child.python, path.join(__dirname, '..', 'backend', '.venv', 'bin', 'python'))
  assert.deepEqual(child.argv.slice(1), ['runserver', '127.0.0.1:8000'])
  assert.equal(child.env.PLANTPAL_RECOGNITION_ENABLED, undefined)
})
