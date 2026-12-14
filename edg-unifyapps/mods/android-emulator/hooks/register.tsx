import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import type { EmuStatus, ScreenElement } from '../types'

const PANE = 'android-emulator'
const TITLE = 'Android emulator'
// The helper script lives at a fixed place per user (installed by the README step):
// %USERPROFILE%\.claude\edg-emulator\emu.ps1, or the path in EDG_EMU_SCRIPT if set.
let scriptPath = ''
async function script($: any): Promise<string> {
  if (scriptPath) return scriptPath
  const custom = await $.env.get('EDG_EMU_SCRIPT')
  if (custom) { scriptPath = custom; return scriptPath }
  const home = (await $.env.get('USERPROFILE')) ?? ''
  scriptPath = `${home.replace(/\\/g, '/')}/.claude/edg-emulator/emu.ps1`
  return scriptPath
}
// The picture: COLS cells wide, ROWS cells tall, two pixels per cell (half blocks).
const COLS = 44
const ROWS = 48
const KEY = 'screen'

const status = atom({ plugin: 'android-emulator', key: 'status' } as const,
  { online: false, serial: '', width: 1080, height: 2400, note: 'Not checked yet' }, { shape: 'status-1' })
const elements = atom({ plugin: 'android-emulator', key: 'elements' } as const, [] as ScreenElement[], { shape: 'elements-1' })
const auto = atom({ plugin: 'android-emulator', key: 'auto' } as const, true, { shape: 'auto-1' })
// A real screenshot (JPEG, base64 "w h data") for surfaces that draw pictures (desktop, editor, phone).
const shot = atom({ plugin: 'android-emulator', key: 'shot' } as const, '', { shape: 'shot-1' })
const SHOT_WIDTH = 360
// Set by the render hook: whether the last surface that drew the pane can show a real picture.
let wantsShot = false

const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
function fromB64(s: string): Uint8Array {
  const clean = s.replace(/[^A-Za-z0-9+/]/g, '')
  const out = new Uint8Array(Math.floor((clean.length * 3) / 4))
  let o = 0
  for (let i = 0; i < clean.length; i += 4) {
    const n = (B64.indexOf(clean[i]) << 18) | (B64.indexOf(clean[i + 1]) << 12) |
      ((B64.indexOf(clean[i + 2] ?? 'A') & 63) << 6) | (B64.indexOf(clean[i + 3] ?? 'A') & 63)
    if (o < out.length) out[o++] = (n >> 16) & 255
    if (o < out.length) out[o++] = (n >> 8) & 255
    if (o < out.length) out[o++] = n & 255
  }
  return out
}
function toB64(b: Uint8Array): string {
  let s = ''
  for (let i = 0; i < b.length; i += 3) {
    const n = (b[i] << 16) | ((b[i + 1] ?? 0) << 8) | (b[i + 2] ?? 0)
    s += B64[(n >> 18) & 63] + B64[(n >> 12) & 63] + (i + 1 < b.length ? B64[(n >> 6) & 63] : '=') + (i + 2 < b.length ? B64[n & 63] : '=')
  }
  return s
}

// Half-block cells: the top pixel is the glyph's color, the bottom pixel the background.
function cellsFromRgb(rgb: Uint8Array): string {
  const words = new Uint32Array(COLS * ROWS * 3)
  const px = (x: number, y: number) => {
    const i = (y * COLS + x) * 3
    return (rgb[i] << 16) | (rgb[i + 1] << 8) | rgb[i + 2]
  }
  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      const w = (r * COLS + c) * 3
      words[w] = 0x2580
      words[w + 1] = px(c, r * 2)
      words[w + 2] = px(c, r * 2 + 1)
    }
  }
  return toB64(new Uint8Array(words.buffer))
}
function blankCells(): string {
  const words = new Uint32Array(COLS * ROWS * 3)
  for (let i = 0; i < COLS * ROWS; i++) { words[i * 3] = 0x20; words[i * 3 + 1] = 0x01000000; words[i * 3 + 2] = 0x202020 }
  return toB64(new Uint8Array(words.buffer))
}

let busy = false
let lastCells = ''


async function helper($: any, args: string[]) {
    const r = await $.process.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', await script($), ...args], { timeoutMs: 60000 })
    return String(r.stdout ?? '').trim()
  }

async function refreshStatus($: any): Promise<EmuStatus> {
    const out = await helper($, ['status'])
    const m = out.match(/^online (\S+) (\d+)x(\d+)/)
    const s: EmuStatus = m
      ? { online: true, serial: m[1], width: Number(m[2]), height: Number(m[3]), note: `${m[1]} ${m[2]}x${m[3]}` }
      : { online: false, serial: '', width: 1080, height: 2400, note: 'No emulator running. Press Start.' }
    await update($, status, () => s)
    return s
  }

async function refreshFrame($: any) {
    const out = await helper($, ['frame', String(COLS), String(ROWS * 2)])
    const parts = out.split(' ')
    if (parts.length < 3) return
    lastCells = cellsFromRgb(fromB64(parts[2]))
    await $.ui.blit({ requestId: PANE, key: KEY, cells: lastCells, columns: COLS, rows: ROWS })
    if (wantsShot) {
      const jpg = await helper($, ['jpeg', String(SHOT_WIDTH), '60'])
      if (/^\d+ \d+ /.test(jpg)) await update($, shot, () => jpg)
    }
  }

async function refreshElements($: any) {
    const out = await helper($, ['elements'])
    let list: ScreenElement[] = []
    try { const v = JSON.parse(out || '[]'); list = Array.isArray(v) ? v : [v] } catch { list = [] }
    await update($, elements, () => list)
  }

async function refreshAll($: any, withElements = true) {
    if (busy) return
    busy = true
    try {
      const s = await refreshStatus($)
      if (!s.online) return
      await refreshFrame($)
      if (withElements) await refreshElements($)
    } catch (err) {
      await update($, status, old => ({ ...old, note: `Error: ${String(err).slice(0, 120)}` }))
    } finally { busy = false }
  }

async function act($: any, args: string[]) {
    await helper($, args)
    await $.clock.sleep(600)
    await refreshAll($)
  }

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({ name: 'emulator', description: 'Show the Android emulator in a pane beside the chat' })
    let tick = 0
    $.clock.every(2000, async () => {
      if (!(await read($, auto))) return
      tick++
      await refreshAll($, tick % 3 === 0)
    })
    return next(e)
  })

  on('command.run', { command: 'emulator' }, async $ => {
    const opened = await $.ui.open({ id: PANE, title: TITLE, focus: true })
    void refreshAll($)
    const panes = await $.ui.panes()
    return {
      text: opened.isPlaced
        ? 'Android emulator pane opened.'
        : `Android emulator pane not drawn: ${(opened as any).reason ?? 'unknown reason'}. Panes: ${JSON.stringify(panes).slice(0, 300)}`,
    }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const ui = $.ui.resolve(e) as any
    const { Box, Text, Button, Input } = ui
    const Raster = ui.Raster
    const s = await read($, status)
    const list = await read($, elements)
    const isAuto = await read($, auto)
    // The terminal draws the half-block Raster; the desktop, editor and phone draw a real screenshot in an Svg.
    const Svg = e.surface === 'terminal' ? undefined : ui.Svg
    wantsShot = Boolean(Svg)
    const pic = Svg ? await read($, shot) : ''
    const [pw, ph, pdata] = pic ? pic.split(' ') : ['0', '0', '']
    const sx = (x: number) => String(Math.round(x))
    const W = s.width, H = s.height

    return (
      <Box flexDirection="column">
        <Box flexDirection="row" flexWrap="wrap">
          <Button key="start" onPress={() => void (async () => { await helper($, ['start']); await update($, status, o => ({ ...o, note: 'Starting the emulator (about 30 s)...' })) })()}>Start</Button>
          <Button key="refresh" onPress={() => void refreshAll($)}>Refresh</Button>
          <Button key="auto" onPress={() => void update($, auto, v => !v)}>{isAuto ? 'Auto: on' : 'Auto: off'}</Button>
          <Button key="back" onPress={() => void act($, ['key', '4'])}>Back</Button>
          <Button key="home" onPress={() => void act($, ['key', '3'])}>Home</Button>
          <Button key="recents" onPress={() => void act($, ['key', '187'])}>Apps</Button>
          <Button key="up" onPress={() => void act($, ['swipe', sx(W / 2), sx(H * 0.7), sx(W / 2), sx(H * 0.3)])}>Scroll down</Button>
          <Button key="down" onPress={() => void act($, ['swipe', sx(W / 2), sx(H * 0.3), sx(W / 2), sx(H * 0.7)])}>Scroll up</Button>
        </Box>
        <Text dimColor>{s.note}</Text>
        {Svg
          ? (pdata
              ? <Svg alt="Android emulator screen" width={Number(pw)} height={Number(ph)}
                  source={`<svg xmlns="http://www.w3.org/2000/svg" width="${pw}" height="${ph}" viewBox="0 0 ${pw} ${ph}"><image href="data:image/jpeg;base64,${pdata}" width="${pw}" height="${ph}"/></svg>`} />
              : <Text dimColor>Waiting for the first screenshot...</Text>)
          : Raster
            ? <Raster key={KEY} columns={COLS} rows={ROWS} cells={lastCells || blankCells()} />
            : <Text dimColor>This surface cannot draw the screen picture; the buttons below still work.</Text>}
        <Input key="type" label="Type: " placeholder="text to type into the focused field" submitLabel="send"
          onSubmit={(value: string) => void act($, ['text', value])} />
        <Text dimColor>Tap on screen:</Text>
        <Box flexDirection="row" flexWrap="wrap">
          {list.length === 0 && <Text dimColor>No elements read yet.</Text>}
          {list.map((el, i) => (
            <Button key={`el-${i}-${el.x}-${el.y}`} onPress={() => void act($, ['tap', sx(el.x), sx(el.y)])}>{el.label}</Button>
          ))}
        </Box>
      </Box>
    )
  })
}
