const retryInterval = 10_000

export function watchVisible(streamUrl: string, refresh: (signal: AbortSignal) => Promise<void>) {
  function watch() {
    const controller = new AbortController()
    const { signal } = controller
    let source: EventSource | undefined
    let timer: number | undefined
    let streamReady = false
    let refreshFailed = false
    let busy = false
    let queued = false

    function scheduleFallback() {
      if (timer !== undefined || signal.aborted || busy || (streamReady && !refreshFailed)) return
      timer = window.setTimeout(() => {
        timer = undefined
        if (!source || source.readyState === EventSource.CLOSED) connect()
        void run()
      }, retryInterval)
    }

    async function run() {
      if (signal.aborted) return
      if (busy) {
        queued = true
        return
      }

      window.clearTimeout(timer)
      timer = undefined
      busy = true
      try {
        await refresh(signal)
        refreshFailed = false
      } catch {
        refreshFailed = true
      } finally {
        busy = false
        if (queued && !signal.aborted) {
          queued = false
          void run()
        } else {
          scheduleFallback()
        }
      }
    }

    function connect() {
      if (typeof EventSource === 'undefined') return
      const connection = new EventSource(streamUrl)
      source = connection

      function changed() {
        if (signal.aborted || source !== connection) return
        streamReady = true
        void run()
      }

      connection.addEventListener('changed', changed)
      connection.onmessage = event => {
        if (event.data === 'changed') changed()
      }
      connection.onerror = () => {
        if (signal.aborted || source !== connection) return
        streamReady = false
        scheduleFallback()
      }
    }

    connect()
    scheduleFallback()
    return {
      refresh: run,
      stop() {
        controller.abort()
        source?.close()
        window.clearTimeout(timer)
      },
    }
  }

  let active: ReturnType<typeof watch> | undefined
  function visibilityChanged() {
    active?.stop()
    active = document.hidden ? undefined : watch()
  }

  document.addEventListener('visibilitychange', visibilityChanged)
  visibilityChanged()
  return {
    refresh() { void active?.refresh() },
    stop() {
      document.removeEventListener('visibilitychange', visibilityChanged)
      active?.stop()
      active = undefined
    },
  }
}
