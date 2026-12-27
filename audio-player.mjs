// Plays one audio file. Used by the "Listen" section of each plugin page.
export default {
  render({ model, el }) {
    const audio = document.createElement("audio");
    audio.controls = true;
    audio.preload = "none";
    audio.src = model.get("src");
    audio.style.width = "100%";
    el.append(audio);
  },
};
