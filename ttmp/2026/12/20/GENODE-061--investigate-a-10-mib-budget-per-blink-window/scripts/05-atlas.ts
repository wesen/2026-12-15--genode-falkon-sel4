// Fixture for the existing Atlas desktop API. No per-view worker in the shared cases.
type WindowEntry = {app: string, id: number, w: number, h: number}
type Child = {name: string, bytes?: number, caps?: number}
declare const MODE: 'shared'|'flat'|'split'|'studio'
declare const CONTENT: string
declare const genode: {
  log(s: string): void
  publish(s: string): void
  request(s: string): void
  onstate: (topic: string, data: string) => void
}

const counts = [0, 1, 2, 4, 6, 1, 0]
let step = 0, epoch = 0, windows: WindowEntry[] = []
const external = MODE === 'split' || MODE === 'studio'
const mark = (v: string) => genode.log('M61 ' + v)
const inspect = () => genode.request('inspect | open: yes\n-\n')
const dimensions = {w: 624, h: 524} // three columns, two rows with 8 px margins
function layout() {
  const count = external ? windows.length : counts[step]
  let scene = 'scene | serial: ' + epoch + ' | focus: 0\n'
  let layers = 0
  if (!external) {
    while (document.querySelectorAll('article').length > count)
      document.querySelector('article:last-of-type')!.remove()
  }
  for (let i = 0; i < count; ++i) {
    const x = (i % 3) * 640 + 8, y = Math.floor(i / 3) * 540 + 8
    let id = 0
    if (external) {
      const entry = windows[i]
      if (entry.w !== dimensions.w || entry.h !== dimensions.h) {
        genode.request('request | serial: ' + epoch + ' | id: ' + entry.id +
          ' | width: ' + dimensions.w + ' | height: ' + dimensions.h + '\n-\n')
        continue
      }
      id = entry.id
    } else if (!document.getElementById('item' + i)) {
      const el = document.createElement('article')
      el.id = 'item' + i
      el.style.left = x + 'px'
      el.style.top = y + 'px'
      el.innerHTML = CONTENT
      document.body.appendChild(el)
    }
    if (MODE !== 'flat') {
      scene += '+ layer | id: ' + id + ' | x: ' + x + ' | y: ' + y +
        ' | w: ' + dimensions.w + ' | h: ' + dimensions.h + '\n'
      ++layers
    }
  }
  genode.publish(scene + '-\n')
  mark('scene step=' + step + ' n=' + count + ' layers=' + layers)
}
genode.onstate = (topic, text) => {
  if (topic === 'windows') {
    const state = JSON.parse(text)
    epoch = state.serial
    windows = state.windows.filter((w: WindowEntry) => w.app.startsWith('fleet/'))
      .sort((a: WindowEntry, b: WindowEntry) => a.id - b.id)
    layout()
    inspect()
  } else if (topic === 'menu') {
    if (!external && step + 1 < counts.length) layoutNext()
    inspect()
  } else if (topic === 'components') {
    const children: Child[] = JSON.parse(text)
    const row = (name: string) => {
      const c = children.find(v => v.name === name)
      return [c?.bytes, c?.caps]
    }
    mark('ram ' + JSON.stringify([step, ...row('shell'), ...row('wm'), ...row('fleet')]))
  }
}
function layoutNext() {
  ++step
  layout()
}
