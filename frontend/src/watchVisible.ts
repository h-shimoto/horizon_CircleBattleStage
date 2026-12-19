// 取得が終わってから次を予約する。非表示中は止め、タブ復帰時はすぐに取り直す。
export function watchVisible(refresh: (signal: AbortSignal) => Promise<void>, immediate = false) {
  const controller = new AbortController()
  const { signal } = controller
  let timer: number | undefined
  let busy = false

  function schedule() {
    if (!signal.aborted && !document.hidden) timer = window.setTimeout(run, 5000)
  }

  async function run() {
    if (busy || document.hidden || signal.aborted) return
    busy = true
    try {
      await refresh(signal)
    } finally {
      busy = false
      schedule()
    }
  }

  function visibilityChanged() {
    window.clearTimeout(timer)
    if (!document.hidden) void run()
  }

  document.addEventListener('visibilitychange', visibilityChanged)
  if (immediate) void run()
  else schedule()
  return () => {
    controller.abort()
    window.clearTimeout(timer)
    document.removeEventListener('visibilitychange', visibilityChanged)
  }
}
