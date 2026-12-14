export type ScreenElement = { label: string; x: number; y: number }
export type EmuStatus = { online: boolean; serial: string; width: number; height: number; note: string }

declare module 'claude-code' {
  interface PluginState {
    'android-emulator': {
      status: Shaped<EmuStatus>
      elements: Shaped<ScreenElement[]>
      auto: Shaped<boolean>
      shot: Shaped<string>
    }
  }
}
