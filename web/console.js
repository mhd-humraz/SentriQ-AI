const $ = s => document.querySelector(s)
const video = $('video')
let stream, url, generation = 0

function reset() {
  generation++
  stream?.getTracks().forEach(track => track.stop())
  stream = null
  if (url) URL.revokeObjectURL(url)
  url = null
  video.srcObject = null
  video.removeAttribute('src')
  video.load()
  video.hidden = $('#stop').disabled = $('#devices').hidden = true
  $('#empty').hidden = false
  $('#state').textContent = 'IDLE'
  $('#message').textContent = ''
}

async function preview(file, device) {
  reset()
  const current = generation
  $('#stop').disabled = false
  $('#state').textContent = 'OPENING'
  try {
    if (file) {
      url = URL.createObjectURL(file)
      video.src = url
    } else {
      const media = await navigator.mediaDevices.getUserMedia({
        video: device ? {deviceId:{exact:device}} : true, audio:false
      })
      if (generation !== current) return media.getTracks().forEach(t=>t.stop())
      stream = media
      const track = stream.getVideoTracks()[0]
      track.onended = () => {
        if (generation !== current) return
        reset()
        $('#message').textContent = 'Camera disconnected. Reconnect to resume.'
      }
      video.srcObject = stream
      const devices = await navigator.mediaDevices.enumerateDevices()
      if (generation !== current) return
      $('#devices').replaceChildren(...devices.filter(d=>d.kind==='videoinput')
        .map(d=>new Option(d.label || 'Camera',d.deviceId)))
      $('#devices').value = track.getSettings().deviceId
      $('#devices').hidden = false
    }
    video.hidden = false
    $('#empty').hidden = true
    await video.play()
    if (generation === current) $('#state').textContent = file ? 'LOCAL FILE' : 'CAMERA'
  } catch {
    if (generation !== current) return
    reset()
    $('#message').textContent = file ? 'Unsupported video. Try a browser-compatible MP4.' :
      'Camera unavailable. Check permissions and close other camera apps.'
  }
}

$('#start').onclick = () => preview()
$('#devices').onchange = e => preview(null,e.target.value)
$('#stop').onclick = reset
$('#open').onclick = () => $('#file').click()
$('#file').onchange = e => {
  if (e.target.files.length) preview(e.target.files[0])
  e.target.value = ''
}
window.addEventListener('pagehide',reset)

async function api(path, data) {
  const res = await fetch('/api/'+path, data ? {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)
  } : {cache:'no-store'})
  if (res.status === 401 && path !== 'login') {
    reset()
    $('dialog').close()
    $('#console').hidden = $('#exit').hidden = true
    $('#welcome').hidden = false
    return
  }
  const body = await res.json()
  if (!res.ok) throw Error(typeof body.detail==='string' ? body.detail : 'Check all fields')
  return body
}

async function refresh() {
  const data = await api('workspace')
  if (!data) return
  $('#welcome').hidden = true
  $('#console').hidden = $('#exit').hidden = false
  $('#account').textContent = data.user.name+' / '+data.user.role.toUpperCase()
  $('#new').hidden = data.user.role !== 'operator'
  $('#list').textContent = data.stations.length ? '' : 'No stations registered'
  for (const item of data.stations) {
    const row = document.createElement('div')
    const detail = document.createElement('span')
    row.textContent = item.camera
    detail.textContent = item.event+' / '+item.zone
    row.append(detail)
    $('#list').append(row)
  }
}
for (const [selector,path] of [['#login','login'],['#station','stations']]) {
  const form = $(selector)
  form.onsubmit = async e => {
    e.preventDefault()
    const msg = form.querySelector('p')
    msg.textContent = ''
    try {
      await api(path,Object.fromEntries(new FormData(form)))
      form.reset()
      $('dialog').close()
      await refresh()
    } catch (error) { msg.textContent = error.message }
  }
}
$('#new').onclick = () => $('dialog').showModal()
$('#cancel').onclick = () => $('dialog').close()
$('#exit').onclick = async () => {
  reset()
  try {
    await api('logout',{})
    location.reload()
  } catch { $('#error').textContent = 'Sign-out failed. Retry when connected.' }
}
refresh().catch(()=> $('#error').textContent = 'Workspace unavailable. Reload to retry.')
