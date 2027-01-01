export function setup() {
  const root = document.querySelector("article");
  const $ = (s) => root.querySelector(s);
  const video = $("video");
  let stream,
    url,
    generation = 0;

  let recorder, timer;
  const record = $("#record");
  function stopRecording() {
    clearInterval(timer);
    if (recorder?.state === "recording") recorder.stop();
    record.textContent = "Record clip";
    $("#duration").textContent = "Silent · 60 second limit";
  }
  record.onclick = () => {
    if (recorder?.state === "recording") return stopRecording();
    if (
      !stream ||
      !confirm(
        "Only record authorized footage. Save a silent clip to this device?",
      )
    )
      return;
    try {
      const chunks = [];
      const active = new MediaRecorder(stream);
      const started = Date.now();
      recorder = active;
      active.ondataavailable = (e) => {
        if (e.data.size) chunks.push(e.data);
      };
      active.onstop = () => {
        if (recorder === active) stopRecording();
        if (!chunks.length || !video.isConnected) return;
        const link = document.createElement("a");
        const type = active.mimeType || chunks[0].type;
        link.href = URL.createObjectURL(new Blob(chunks, { type }));
        link.download =
          "sentriq-" + started + (type.includes("mp4") ? ".mp4" : ".webm");
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 30000);
      };
      active.onerror = () => {
        $("#message").textContent =
          "Recording interrupted. Check the downloaded clip.";
      };
      active.start(1000);
      record.textContent = "Stop & save";
      $("#duration").textContent = "● Recording";
      timer = setInterval(() => {
        const seconds = Math.floor((Date.now() - started) / 1000);
        $("#duration").textContent = "● Recording · " + seconds + "s / 60s";
        if (seconds >= 60) stopRecording();
      }, 250);
    } catch {
      $("#message").textContent = "Recording unavailable in this browser.";
    }
  };

  function reset() {
    stopRecording();
    $("#capture").hidden = true;
    generation++;
    stream?.getTracks().forEach((track) => track.stop());
    stream = null;
    if (url) URL.revokeObjectURL(url);
    url = null;
    video.srcObject = null;
    video.removeAttribute("src");
    video.load();
    if (!video.isConnected) return;
    video.hidden = $("#stop").disabled = $("#devices").hidden = true;
    $("#empty").hidden = false;
    $("#state").textContent = "IDLE";
    $("#message").textContent = "";
  }

  async function preview(file, device) {
    reset();
    const current = generation;
    $("#stop").disabled = false;
    $("#state").textContent = "OPENING";
    try {
      if (file) {
        url = URL.createObjectURL(file);
        video.src = url;
      } else {
        const media = await navigator.mediaDevices.getUserMedia({
          video: device ? { deviceId: { exact: device } } : true,
          audio: false,
        });
        if (generation !== current)
          return media.getTracks().forEach((t) => t.stop());
        stream = media;
        const track = stream.getVideoTracks()[0];
        track.onended = () => {
          if (generation !== current) return;
          reset();
          $("#message").textContent =
            "Camera disconnected. Reconnect to resume.";
        };
        video.srcObject = stream;
        const devices = await navigator.mediaDevices.enumerateDevices();
        if (generation !== current) return;
        $("#devices").replaceChildren(
          ...devices
            .filter((d) => d.kind === "videoinput")
            .map((d) => new Option(d.label || "Camera", d.deviceId)),
        );
        $("#devices").value = track.getSettings().deviceId;
        $("#devices").hidden = false;
      }
      video.hidden = false;
      $("#empty").hidden = true;
      await video.play();
      if (generation === current && !file && window.MediaRecorder)
        $("#capture").hidden = false;
      if (generation === current)
        $("#state").textContent = file ? "LOCAL FILE" : "CAMERA";
    } catch {
      if (generation !== current) return;
      reset();
      $("#message").textContent = file
        ? "Unsupported video. Try a browser-compatible MP4."
        : "Camera unavailable. Check permissions and close other camera apps.";
    }
  }

  $("#start").onclick = () => preview();
  $("#devices").onchange = (e) => preview(null, e.target.value);
  $("#stop").onclick = reset;
  $("#open").onclick = () => $("#file").click();
  $("#file").onchange = (e) => {
    if (e.target.files.length) preview(e.target.files[0]);
    e.target.value = "";
  };
  window.addEventListener("pagehide", reset);

  return () => {
    window.removeEventListener("pagehide", reset);
    reset();
  };
}
