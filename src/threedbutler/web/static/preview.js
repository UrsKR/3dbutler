/*
 * Details page: the 3D view (PRV-01, PRV-03, PRV-06, PRV-07, PRV-11, DET-03).
 * The section carries the file to show; large files wait for "Show preview" (PRV-07).
 * edit.js puts another section in its place if the file is gone (FED-09), and says so with "threedbutler:view".
 */
import { dimensions, loadModel, showModel } from "viewer";

async function start(section) {
  const status = section.querySelector(".viewer-status");
  const name = section.dataset.name;
  section.dataset.state = "loading";
  status.hidden = false;
  status.textContent = `Loading ${name}…`;
  try {
    const object = await loadModel(section.dataset.src, section.dataset.format);
    if (!section.isConnected) return;
    const view = showModel(section.querySelector("canvas"), object);
    section.querySelector(".dimensions").textContent = dimensions(object);
    section.querySelector(".reset-view").addEventListener("click", () => view.reset());
    section.dataset.objects = String(object.userData.meshes);
    section.dataset.state = "ready";
    status.hidden = true;
  } catch (error) {
    section.dataset.state = "error";
    status.textContent = `${name} could not be shown: ${error.message}.`;
  }
}

/* IMG-06: an image the browser cannot draw shows a message in its place. */
function watch(picture) {
  const showError = () => {
    picture.hidden = true;
    picture.closest(".image-view").querySelector(".viewer-status").hidden = false;
  };
  picture.addEventListener("error", showError);
  if (picture.complete && picture.naturalWidth === 0) showError();
}

function setUp() {
  const section = document.querySelector(".viewer[data-src]");
  const button = section && section.querySelector(".show-preview");
  if (button) button.addEventListener("click", () => { button.remove(); start(section); });
  else if (section) start(section);
  const picture = document.querySelector(".image-view img");
  if (picture) watch(picture);
}

setUp();
document.addEventListener("threedbutler:view", setUp);
