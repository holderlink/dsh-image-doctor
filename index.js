import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { existsSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const execFileAsync = promisify(execFile)
const HERE = path.dirname(fileURLToPath(import.meta.url))
const SCRIPT = path.join(HERE, 'vendor', 'image_doctor.py')
export const name = 'image-doctor'
export const inject = ['tools']

function candidates() {
  const bundled = process.env.USERPROFILE
    ? path.join(process.env.USERPROFILE, '.dsh', 'dsh-runtimes', 'dsh-primary-runtime', 'dependencies', 'python', 'python.exe')
    : undefined
  return [process.env.IMAGE_DOCTOR_PYTHON, bundled, 'python', 'python3']
    .filter(Boolean)
    .filter((c, i, a) => a.indexOf(c) === i)
    .filter((c) => !path.isAbsolute(c) || existsSync(c))
}

let cached

async function run(args, signal) {
  let last
  for (const c of (cached ? [cached] : candidates())) {
    try {
      const { stdout, stderr } = await execFileAsync(c, [SCRIPT, ...args], {
        timeout: 30000,
        windowsHide: true,
        maxBuffer: 2 * 1024 * 1024,
        encoding: 'utf8',
        signal,
      })
      cached = c
      return (stdout || stderr || '').trim()
    } catch (e) {
      last = e
      if (e?.code === 'ENOENT' || e?.code === 'EACCES' || c === 'python' || c === 'python3') continue
      throw new Error([e?.stdout, e?.stderr].filter(Boolean).join('\n').trim() || e?.message)
    }
  }
  throw last ?? new Error('no Python interpreter found; set IMAGE_DOCTOR_PYTHON')
}

const tool = {
  name: 'image_doctor',
  description:
    'Check an image asset for real alpha vs a baked checkerboard or solid background. Reports alpha coverage, border color, and whether white clothing is likely to merge with the background. Local only, no upload.',
  parameters: {
    type: 'object',
    additionalProperties: false,
    required: ['path'],
    properties: {
      path: { type: 'string', description: 'Absolute path to the image.' },
      json: { type: 'boolean', description: 'Return the full report as JSON.' },
    },
  },
  output: {
    schema: { type: 'string' },
    render(_args, value) {
      return [{ type: 'text', text: String(value) }]
    },
  },
  async execute(args, exec) {
    const cli = ['--path', path.resolve(args.path)]
    if (args.json) cli.push('--json')
    return run(cli, exec.signal)
  },
}

export function apply(ctx) {
  ctx.effect(() => ctx.tools.register(tool))
}
