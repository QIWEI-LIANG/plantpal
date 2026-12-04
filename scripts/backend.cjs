const { spawn } = require('node:child_process')
const { existsSync } = require('node:fs')
const path = require('node:path')

const root = path.resolve(__dirname, '..')
const backend = path.join(root, 'backend')
const args = process.argv.slice(2)
if (args[0] === '--') args.shift()
const recognition = args[0] === '--recognition'
if (recognition) args.shift()
if (recognition && args.length === 0) {
  const port = process.env.PLANTPAL_RECOGNITION_PORT ?? '8000'
  args.push('runserver', '127.0.0.1:' + port, '--noreload')
}
const environment = recognition ? '.venv-recognition' : '.venv'
const python = path.join(
  backend,
  environment,
  ...(process.platform === 'win32' ? ['Scripts', 'python.exe'] : ['bin', 'python']),
)

if (!existsSync(python)) {
  console.error(
    recognition
      ? '找不到 backend/.venv-recognition 的 Python。请参阅 docs/phase9b_runtime_setup.md。'
      : '找不到 backend/.venv 的 Python。macOS 请先运行 pnpm setup:macos；其他系统见 README。',
  )
  process.exit(1)
}

const entry = args[0] === '--init'
  ? path.join(__dirname, 'init-backend.py')
  : path.join(backend, 'manage.py')
if (args[0] === '--init') args.shift()

const env = { ...process.env }
if (recognition) {
  env.PLANTPAL_RECOGNITION_ENABLED ??= 'true'
  env.PLANTPAL_RECOGNITION_DEVICE ??= 'cpu'
}
const child = spawn(python, [entry, ...args], { cwd: backend, stdio: 'inherit', env })
for (const signal of ['SIGINT', 'SIGTERM']) {
  process.on(signal, () => child.kill(signal))
}
child.on('error', (error) => {
  console.error(`启动后端失败：${error.message}。移动项目后需在新位置重建虚拟环境。`)
  process.exit(1)
})
child.on('exit', (code, signal) => {
  process.exit(code ?? (signal === 'SIGINT' ? 130 : 1))
})
