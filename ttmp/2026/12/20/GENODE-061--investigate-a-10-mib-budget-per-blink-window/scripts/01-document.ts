// Diagnostic document only. Use the native Studio bridge without building the full client.
declare const TEXT_MODE: boolean
declare const genode: {
  request(body: string): void
  log(text: string): void
  onstate: (topic: string, body: string) => void
}
const read = () => genode.request(JSON.stringify({op: 'read'}))
genode.onstate = (topic, text) => {
  if (topic === 'changed') return read()
  if (topic !== 'state') return
  const {generation, state} = JSON.parse(text)
  const rows = state.tasks
  document.body.style.background = rows.length ? '#b7d3c7' : '#e9eaec'
  if (TEXT_MODE) document.body.textContent = rows.length ? rows[0].title : 'Ready'
  genode.log('PROBE61 generation=' + generation + ' rows=' + rows.length)
}
// Channel::Watch sends the initial generation too. Only one call may be pending.
