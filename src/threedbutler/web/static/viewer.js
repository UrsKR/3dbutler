/*
 * 3D view and thumbnails (SPEC-009 PRV-01, PRV-02, PRV-04, PRV-06, PRV-08, PRV-12; decisions D-2, D-4, D-5;
 * SPEC-020 OBJ-02).
 * Shared by the details page (preview.js) and the overview (thumbnails.js).
 */
import * as THREE from "three";
import { STLLoader } from "three/addons/loaders/STLLoader.js";
import { ThreeMFLoader } from "three/addons/loaders/3MFLoader.js";
import { OBJLoader } from "three/addons/loaders/OBJLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { unzipSync } from "three/addons/libs/fflate.module.js";

const VIEW_DIRECTION = new THREE.Vector3(1, -1.3, 0.9).normalize();  // front right, from above
const MODEL_COLOR = 0x8fa3ba;  // colours from 3MF files are deferred (PRV-09)
export const THUMBNAIL_WIDTH = 400;  // D-2
export const THUMBNAIL_HEIGHT = 300;

// PRV-12: values of <model unit> (3MF Core Specification 3.4), in millimetres
const MM_PER_UNIT = { micron: 0.001, millimeter: 1, centimeter: 10, inch: 25.4, foot: 304.8, meter: 1000 };

/** Millimetres per unit of the 3MF's main model part (D-5); 1 if missing, unknown or unreadable. */
function threeMfScale(data) {
  try {
    const bytes = new Uint8Array(data);
    const text = (entry) => new TextDecoder().decode(entry);
    let target = "3D/3dmodel.model";
    const rels = unzipSync(bytes, { filter: (file) => file.name === "_rels/.rels" })["_rels/.rels"];
    if (rels) {
      for (const [relationship] of text(rels).matchAll(/<Relationship\b[^>]*>/g)) {
        const type = /\bType="([^"]*)"/.exec(relationship);
        const found = /\bTarget="\/?([^"]+)"/.exec(relationship);
        if (type && found && type[1].endsWith("/3dmodel")) target = found[1];
      }
    }
    const part = unzipSync(bytes, { filter: (file) => file.name === target })[target];
    if (!part) return 1;
    const unit = /<model\b[^>]*?\bunit="([^"]*)"/.exec(text(part.subarray(0, 8192)));
    if (!unit) return 1;
    if (!(unit[1] in MM_PER_UNIT)) console.warn(`3D Butler: unknown 3MF unit "${unit[1]}", millimetres assumed`);
    return MM_PER_UNIT[unit[1]] ?? 1;
  } catch (error) {
    return 1;
  }
}

function material() {
  return new THREE.MeshStandardMaterial({ color: MODEL_COLOR, roughness: 0.65, metalness: 0.05,
                                          side: THREE.DoubleSide });
}

/** IMG-06: a reason in plain words instead of the technical one, which goes to the console. */
function inPlainWords(reason, action) {
  try {
    return action();
  } catch (error) {
    console.warn(`3D Butler: ${error.message}`);
    throw new Error(reason);
  }
}

function newRenderer(options) {
  return inPlainWords("this browser cannot show 3D views", () => new THREE.WebGLRenderer(options));
}

/** Fetch and parse an STL, 3MF or OBJ file; resolves to a group of meshes in millimetres, Z up (D-4, D-5). */
export async function loadModel(url, format) {
  const noAnswer = () => { throw new Error("3D Butler did not answer"); };
  const response = await fetch(url).catch(noAnswer);
  if (!response.ok) throw new Error(`the file could not be read (${response.status})`);
  const data = await response.arrayBuffer().catch(noAnswer);
  const group = new THREE.Group();
  if (format === "stl") {
    const geometry = inPlainWords("it is not a readable STL file", () => new STLLoader().parse(data));
    geometry.computeVertexNormals();  // normals stored in STL files are often missing or wrong
    group.add(new THREE.Mesh(geometry, material()));
  } else if (format === "obj") {
    // OBJ-02, Q-194: millimetres and Z up like STL; materials (.mtl) are ignored, lines and points left out
    const parsed = inPlainWords("it is not a readable OBJ file",
                                () => new OBJLoader().parse(new TextDecoder().decode(data)));
    parsed.traverse((node) => {
      if (!node.isMesh) return;
      const geometry = node.geometry;
      geometry.clearGroups();  // one material for the whole mesh
      if (!geometry.attributes.normal) geometry.computeVertexNormals();
      group.add(new THREE.Mesh(geometry, material()));
    });
  } else {
    const unreadable = "it is not a readable 3MF file";
    const parsed = inPlainWords(unreadable, () => new ThreeMFLoader().parse(data));
    if (!parsed) throw new Error(unreadable);
    parsed.traverse((node) => {
      if (!node.isMesh) return;
      if (!node.geometry.attributes.normal) node.geometry.computeVertexNormals();
      (Array.isArray(node.material) ? node.material : [node.material]).forEach((m) => m && m.dispose());
      node.material = material();
    });
    group.add(parsed);
    group.scale.setScalar(threeMfScale(data));  // PRV-12
    group.updateMatrixWorld(true);
  }
  let meshes = 0;
  group.traverse((node) => { if (node.isMesh && node.geometry.attributes.position?.count) meshes += 1; });
  if (meshes === 0) throw new Error("the file contains no objects");
  group.userData.meshes = meshes;
  return group;
}

export function dispose(object) {
  object.traverse((node) => {
    if (node.isMesh) {
      node.geometry.dispose();
      node.material.dispose();
    }
  });
}

/** Bounding box size as "20 × 20 × 12.5 mm" (PRV-06, D-4). */
export function dimensions(object) {
  const size = new THREE.Box3().setFromObject(object).getSize(new THREE.Vector3());
  const mm = (value) => String(Math.round(value * 10) / 10);
  return `${mm(size.x)} × ${mm(size.y)} × ${mm(size.z)} mm`;
}

function stage(object, aspect) {
  const scene = new THREE.Scene();
  scene.add(object);
  const sky = new THREE.HemisphereLight(0xffffff, 0x5a6270, 2.0);
  sky.position.set(0, 0, 1);
  scene.add(sky);
  const camera = new THREE.PerspectiveCamera(35, aspect, 0.1, 1000);
  camera.up.set(0, 0, 1);
  const lamp = new THREE.DirectionalLight(0xffffff, 1.6);
  lamp.position.set(1, 1, 2);
  camera.add(lamp);  // the light moves with the view
  scene.add(camera);
  const sphere = new THREE.Box3().setFromObject(object).getBoundingSphere(new THREE.Sphere());
  const radius = Math.max(sphere.radius, 0.001);
  const distance = radius / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2)) * 1.08;
  camera.position.copy(sphere.center).addScaledVector(VIEW_DIRECTION, distance);
  camera.near = distance / 100;
  camera.far = distance * 100;
  camera.lookAt(sphere.center);
  camera.updateProjectionMatrix();
  return { scene, camera, center: sphere.center };
}

/** Interactive view in canvas: rotate, zoom, pan (PRV-01) and reset (PRV-08). */
export function showModel(canvas, object) {
  const renderer = newRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(window.devicePixelRatio);
  const { scene, camera, center } = stage(object, canvas.clientWidth / Math.max(canvas.clientHeight, 1));
  const controls = new OrbitControls(camera, canvas);
  controls.target.copy(center);
  controls.update();
  controls.saveState();
  const render = () => renderer.render(scene, camera);
  const resize = () => {
    const width = canvas.clientWidth, height = canvas.clientHeight;
    if (!width || !height) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    render();
  };
  controls.addEventListener("change", render);
  new ResizeObserver(resize).observe(canvas);
  resize();
  return {
    reset() { controls.reset(); render(); },
  };
}

let thumbnailRenderer = null;

/** A PNG of the model in the initial view direction (PRV-04, D-2); disposes the object. */
export async function thumbnailBlob(object) {
  if (!thumbnailRenderer) {
    thumbnailRenderer = newRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
    thumbnailRenderer.setPixelRatio(1);
    thumbnailRenderer.setSize(THUMBNAIL_WIDTH, THUMBNAIL_HEIGHT, false);
  }
  const { scene, camera } = stage(object, THUMBNAIL_WIDTH / THUMBNAIL_HEIGHT);
  thumbnailRenderer.render(scene, camera);
  dispose(object);
  return new Promise((resolve, reject) => {
    thumbnailRenderer.domElement.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("no image"))),
                                        "image/png");
  });
}

/** A PNG of an image file, scaled to fit without cropping (SPEC-046 IMG-04); the file is not changed. */
export async function imageThumbnailBlob(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const bitmap = await createImageBitmap(await response.blob());
  const scale = Math.min(THUMBNAIL_WIDTH / bitmap.width, THUMBNAIL_HEIGHT / bitmap.height, 1);
  const width = Math.round(bitmap.width * scale);
  const height = Math.round(bitmap.height * scale);
  const canvas = document.createElement("canvas");
  canvas.width = THUMBNAIL_WIDTH;
  canvas.height = THUMBNAIL_HEIGHT;
  canvas.getContext("2d").drawImage(bitmap, (THUMBNAIL_WIDTH - width) / 2, (THUMBNAIL_HEIGHT - height) / 2, width, height);
  bitmap.close();
  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("no image"))), "image/png");
  });
}
