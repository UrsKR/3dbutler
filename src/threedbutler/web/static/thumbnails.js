/*
 * Overview and the list of models to add to a group (MEM-11): thumbnails for what is on screen are rendered in the background, one after
 * another, stored by the server and shown at once (PRV-04, Q-106).
 * Without JavaScript or WebGL the placeholder stays.
 */
import { imageThumbnailBlob, loadModel, thumbnailBlob } from "viewer";

const queue = [];
const watched = new WeakSet();
let busy = false;

const observer = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (entry.isIntersecting) {
      observer.unobserve(entry.target);
      queue.push(entry.target);
    }
  }
  work();
}, { rootMargin: "200px" });

function watch() {
  document.querySelectorAll("img[data-thumb-source]").forEach((image) => {
    if (!watched.has(image)) {
      watched.add(image);
      observer.observe(image);
    }
  });
}

async function make(image) {
  const holder = image.closest("[data-model-id]");
  const { thumbSource: source, thumbFormat: format } = image.dataset;
  const blob = format === "image"  // IMG-04
    ? await imageThumbnailBlob(source)
    : await thumbnailBlob(await loadModel(source, format));
  const address = `/thumbnails/${encodeURIComponent(holder.dataset.modelId)}/${image.dataset.thumbKey}`;
  const response = await fetch(address, { method: "POST", headers: { "Content-Type": "image/png" }, body: blob });
  if (!response.ok) return;  // e.g. the file changed meanwhile; the next page load tries again
  const { url } = await response.json();
  image.src = url;
  image.classList.remove("placeholder");
  delete image.dataset.thumbSource;
}

async function work() {
  if (busy) return;
  busy = true;
  while (queue.length) {
    const image = queue.shift();
    if (!image.isConnected) continue;
    try {
      await make(image);
    } catch (error) {
      console.warn(`3D Butler: no thumbnail for ${image.dataset.thumbSource}: ${error.message}`);
    }
  }
  busy = false;
}

watch();
new MutationObserver(watch).observe(document.body, { childList: true, subtree: true });  // new results, or a dialog with a list
