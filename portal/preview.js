export function setup() {
  const root = document.querySelector("article");
  const $ = (s) => root.querySelector(s);
  const video = $("video");
  let stream,
    url,
    generation = 0;

  function reset() {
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
