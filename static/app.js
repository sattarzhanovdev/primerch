let sessionId = localStorage.getItem("sessionId") || "";
let currentDesignId = null;
let cachedProducts = [];
let currentLogoDataUrl = "";
let draggingState = null;

function setSessionId(newId) {
  sessionId = newId;
  localStorage.setItem("sessionId", newId);
  document.getElementById("sessionBox").textContent = newId ? `X-Session-Id: ${newId}` : "";
}

setSessionId(sessionId);

async function apiFetch(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (sessionId) headers.set("X-Session-Id", sessionId);
  const res = await fetch(path, { ...options, headers });
  const newSession = res.headers.get("X-Session-Id");
  if (newSession) setSessionId(newSession);
  if (!res.ok) throw new Error(await res.text());
  return res;
}

function fillSelect(select, items, getLabel) {
  select.innerHTML = "";
  for (const it of items) {
    const opt = document.createElement("option");
    opt.value = String(it.id);
    opt.textContent = getLabel(it);
    select.appendChild(opt);
  }
}

function getSelectedProduct() {
  const id = Number(document.getElementById("productSelect").value);
  return cachedProducts.find((p) => p.id === id) || null;
}

function getSelectedVariant(product) {
  const id = Number(document.getElementById("variantSelect").value);
  return (product?.variants || []).find((v) => v.id === id) || null;
}

function updateTemplateImg(variant) {
  const templateImg = document.getElementById("templateImg");
  if (variant?.template_image_path) {
    templateImg.src = mediaUrl(variant.template_image_path);
  } else {
    templateImg.removeAttribute("src");
  }
}

function getSelectedZone(variant) {
  const id = Number(document.getElementById("zoneSelect").value);
  return (variant?.zones || []).find((z) => z.id === id) || null;
}

function updateZoneSelect(variant) {
  const zoneSelect = document.getElementById("zoneSelect");
  fillSelect(zoneSelect, (variant?.zones || []), (z) => `${z.name} (#${z.id})`);
  if ((variant?.zones || [])[0]) zoneSelect.value = String(variant.zones[0].id);
}

function updateVariantAndZones() {
  const product = getSelectedProduct();
  const variantSelect = document.getElementById("variantSelect");

  const variants = product?.variants || [];
  fillSelect(variantSelect, variants, (v) => `${v.sku} (${v.color}/${v.material})`);
  const variant = variants[0] || null;
  if (variant) variantSelect.value = String(variant.id);

  updateZoneSelect(variant);
  updateTemplateImg(variant);
  updateLogoOverlayTransform(variant);
  updateStage();
}

async function loadProducts() {
  const res = await apiFetch("/api/products");
  const products = await res.json();
  cachedProducts = products;
  const productSelect = document.getElementById("productSelect");

  fillSelect(productSelect, products, (p) => `${p.name} (#${p.id})`);
  const product = products[0];
  if (!product) {
    document.getElementById("variantSelect").innerHTML = "";
    document.getElementById("zoneSelect").innerHTML = "";
    document.getElementById("templateImg").removeAttribute("src");
    return;
  }
  productSelect.value = String(product.id);
  updateVariantAndZones();
  updateStage();
}

async function loadTemplates() {
  const sel = document.getElementById("templateSelect");
  if (!sel) return;
  const res = await fetch("/api/admin/templates");
  if (!res.ok) {
    sel.innerHTML = "";
    return;
  }
  const files = await res.json();
  sel.innerHTML = "";
  for (const f of files) {
    const opt = document.createElement("option");
    opt.value = f;
    opt.textContent = f;
    sel.appendChild(opt);
  }
}

async function seedDemo() {
  // Admin endpoints are API-key protected only if API_KEY is configured, so this is safe for local dev.
  const p = await (await fetch("/api/admin/products", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: "Demo T-Shirt", category: "textile" }),
  })).json();

  const form = new FormData();
  form.set("product_id", String(p.id));
  form.set("sku", `DEMO-${Date.now()}`);
  form.set("color", "white");
  form.set("material", "cotton");
  form.set("width", "900");
  form.set("height", "900");
  await fetch("/api/admin/variants", { method: "POST", body: form });
  await loadProducts();
}

function mediaUrl(path) {
  if (!path) return "";
  if (path.startsWith("/media/")) return path;
  if (path.startsWith("media/")) return `/${path}`;
  return `/media/${path}`;
}

function getCurrentIds() {
  return {
    productId: Number(document.getElementById("productSelect").value),
    variantId: Number(document.getElementById("variantSelect").value),
    zoneId: Number(document.getElementById("zoneSelect").value),
  };
}

function getTransform() {
  return {
    x: Number(document.getElementById("xInput").value),
    y: Number(document.getElementById("yInput").value),
    scale: Number(document.getElementById("scaleInput").value),
    rotation_deg: Number(document.getElementById("rotInput").value),
    mirrored: document.getElementById("mirrorInput").checked,
  };
}

function clampNumber(v, min, max) {
  return Math.max(min, Math.min(max, v));
}

function debounce(fn, ms) {
  let t = null;
  return (...args) => {
    if (t) clearTimeout(t);
    t = setTimeout(() => fn(...args), ms);
  };
}

const debouncedPreview = debounce(() => renderPreview().catch(() => {}), 180);

function getStageMetrics(variant) {
  const templateImg = document.getElementById("templateImg");
  if (!templateImg?.src || !variant) return null;
  const rect = templateImg.getBoundingClientRect();
  if (rect.width < 2 || rect.height < 2) return null;
  return {
    rect,
    sx: rect.width / variant.width,
    sy: rect.height / variant.height,
  };
}

function updateLogoOverlayTransform(variant) {
  const logoOverlay = document.getElementById("logoOverlay");
  if (!logoOverlay || !variant) return;
  if (!currentLogoDataUrl) return;

  const nw = logoOverlay.naturalWidth || 0;
  const nh = logoOverlay.naturalHeight || 0;
  if (nw <= 0 || nh <= 0) return;

  const scale = Number(document.getElementById("scaleInput").value) || 1;
  const rot = Number(document.getElementById("rotInput").value) || 0;
  const mirrored = document.getElementById("mirrorInput").checked;

  const w = nw * scale;
  const h = nh * scale;
  logoOverlay.dataset.logoW = String(w);
  logoOverlay.dataset.logoH = String(h);

  const flip = mirrored ? " scaleX(-1)" : "";
  logoOverlay.style.transform = `rotate(${rot}deg)${flip}`;
}

function updateLogoOverlayPosition({ variant, zone, sx, sy }) {
  const logoOverlay = document.getElementById("logoOverlay");
  if (!logoOverlay) return;

  if (!currentLogoDataUrl) {
    logoOverlay.removeAttribute("src");
    logoOverlay.style.display = "none";
    return;
  }

  const x = Number(document.getElementById("xInput").value) || 0;
  const y = Number(document.getElementById("yInput").value) || 0;

  const wTpl = Number(logoOverlay.dataset.logoW || 0);
  const hTpl = Number(logoOverlay.dataset.logoH || 0);
  if (wTpl > 0 && hTpl > 0) {
    logoOverlay.style.width = `${wTpl * sx}px`;
    logoOverlay.style.height = `${hTpl * sy}px`;
  }

  logoOverlay.style.display = "block";
  if (logoOverlay.src !== currentLogoDataUrl) logoOverlay.src = currentLogoDataUrl;
  logoOverlay.style.left = `${(zone.x + x) * sx}px`;
  logoOverlay.style.top = `${(zone.y + y) * sy}px`;
}

function updateStage() {
  const product = getSelectedProduct();
  const variant = getSelectedVariant(product);
  const zone = getSelectedZone(variant);

  const templateImg = document.getElementById("templateImg");
  const zoneBox = document.getElementById("zoneBox");

  if (!variant || !zone || !templateImg || !templateImg.src) {
    if (zoneBox) zoneBox.style.display = "none";
    return;
  }

  const render = () => {
    const m = getStageMetrics(variant);
    if (!m) return;
    const { sx, sy } = m;

    zoneBox.style.display = "block";
    zoneBox.style.left = `${zone.x * sx}px`;
    zoneBox.style.top = `${zone.y * sy}px`;
    zoneBox.style.width = `${zone.width * sx}px`;
    zoneBox.style.height = `${zone.height * sy}px`;

    updateLogoOverlayPosition({ variant, zone, sx, sy });
  };

  if (templateImg.complete) render();
  else templateImg.onload = render;
}

async function renderPreview() {
  const { variantId, zoneId } = getCurrentIds();
  const t = getTransform();
  const file = document.getElementById("logoInput").files[0];
  if (!file) throw new Error("Выбери файл логотипа");

  const form = new FormData();
  form.set("variant_id", String(variantId));
  form.set("zone_id", String(zoneId));
  form.set("x", String(t.x));
  form.set("y", String(t.y));
  form.set("scale", String(t.scale));
  form.set("rotation_deg", String(t.rotation_deg));
  form.set("mirrored", String(t.mirrored));
  form.set("logo", file);

  const res = await apiFetch("/api/render/preview", { method: "POST", body: form });
  const blob = await res.blob();
  document.getElementById("previewImg").src = URL.createObjectURL(blob);
}

async function saveDesign() {
  const { variantId, zoneId } = getCurrentIds();
  const t = getTransform();
  const file = document.getElementById("logoInput").files[0];
  if (!file) throw new Error("Выбери файл логотипа");

  const form = new FormData();
  form.set("variant_id", String(variantId));
  form.set("zone_id", String(zoneId));
  form.set("x", String(t.x));
  form.set("y", String(t.y));
  form.set("scale", String(t.scale));
  form.set("rotation_deg", String(t.rotation_deg));
  form.set("mirrored", String(t.mirrored));
  form.set("logo", file);

  const res = await apiFetch("/api/designs", { method: "POST", body: form });
  const design = await res.json();
  currentDesignId = design.id;
  document.getElementById("designBox").textContent = `design_id: ${design.id}`;
}

async function renderSaved() {
  if (!currentDesignId) throw new Error("Сначала сохрани дизайн");
  const res = await apiFetch(`/api/render/designs/${currentDesignId}/preview`, { method: "POST" });
  const blob = await res.blob();
  document.getElementById("previewImg").src = URL.createObjectURL(blob);
}

document.getElementById("refreshBtn").addEventListener("click", () => {
  loadProducts().catch(alert);
  loadTemplates().catch(() => {});
});
document.getElementById("seedBtn").addEventListener("click", () => seedDemo().catch(alert));
document.getElementById("previewBtn").addEventListener("click", () => renderPreview().catch(alert));
document.getElementById("saveBtn").addEventListener("click", () => saveDesign().catch(alert));
document.getElementById("renderSavedBtn").addEventListener("click", () => renderSaved().catch(alert));

document.getElementById("productSelect").addEventListener("change", () => {
  updateVariantAndZones();
});

document.getElementById("variantSelect").addEventListener("change", () => {
  const product = getSelectedProduct();
  const variant = getSelectedVariant(product);
  updateZoneSelect(variant);
  updateTemplateImg(variant);
  updateLogoOverlayTransform(variant);
  updateStage();
});

document.getElementById("zoneSelect").addEventListener("change", () => {
  updateStage();
});

document.getElementById("scaleInput").addEventListener("input", () => {
  const variant = getSelectedVariant(getSelectedProduct());
  updateLogoOverlayTransform(variant);
  updateStage();
  debouncedPreview();
});
document.getElementById("rotInput").addEventListener("input", () => {
  const variant = getSelectedVariant(getSelectedProduct());
  updateLogoOverlayTransform(variant);
  updateStage();
  debouncedPreview();
});
document.getElementById("mirrorInput").addEventListener("change", () => {
  const variant = getSelectedVariant(getSelectedProduct());
  updateLogoOverlayTransform(variant);
  updateStage();
  debouncedPreview();
});
document.getElementById("xInput").addEventListener("input", () => {
  updateStage();
  debouncedPreview();
});
document.getElementById("yInput").addEventListener("input", () => {
  updateStage();
  debouncedPreview();
});

document.getElementById("logoInput").addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  currentLogoDataUrl = await new Promise((resolve) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result || ""));
    r.readAsDataURL(file);
  });
  const variant = getSelectedVariant(getSelectedProduct());
  const logoOverlay = document.getElementById("logoOverlay");
  logoOverlay.src = currentLogoDataUrl;
  await new Promise((resolve) => {
    if (logoOverlay.complete && (logoOverlay.naturalWidth || 0) > 0) return resolve();
    const onLoad = () => {
      logoOverlay.removeEventListener("load", onLoad);
      resolve();
    };
    logoOverlay.addEventListener("load", onLoad);
  });
  updateLogoOverlayTransform(variant);
  updateStage();
});

// Dragging on template
const logoOverlay = document.getElementById("logoOverlay");
logoOverlay.addEventListener("pointerdown", (ev) => {
  const product = getSelectedProduct();
  const variant = getSelectedVariant(product);
  const zone = getSelectedZone(variant);
  const templateImg = document.getElementById("templateImg");
  if (!variant || !zone || !templateImg?.src) return;
  const rect = templateImg.getBoundingClientRect();
  if (rect.width < 2 || rect.height < 2) return;
  if (!currentLogoDataUrl) return;

  ev.preventDefault();
  logoOverlay.setPointerCapture(ev.pointerId);
  const sx = rect.width / variant.width;
  const sy = rect.height / variant.height;
  draggingState = {
    pointerId: ev.pointerId,
    sx,
    sy,
    startClientX: ev.clientX,
    startClientY: ev.clientY,
    startX: Number(document.getElementById("xInput").value) || 0,
    startY: Number(document.getElementById("yInput").value) || 0,
    zone,
    variant,
  };
});

logoOverlay.addEventListener("pointermove", (ev) => {
  if (!draggingState || ev.pointerId !== draggingState.pointerId) return;
  const dxStage = ev.clientX - draggingState.startClientX;
  const dyStage = ev.clientY - draggingState.startClientY;
  const dxTpl = dxStage / draggingState.sx;
  const dyTpl = dyStage / draggingState.sy;

  const newX = clampNumber(draggingState.startX + dxTpl, 0, draggingState.zone.width);
  const newY = clampNumber(draggingState.startY + dyTpl, 0, draggingState.zone.height);

  document.getElementById("xInput").value = String(Math.round(newX));
  document.getElementById("yInput").value = String(Math.round(newY));

  updateLogoOverlayPosition({
    variant: draggingState.variant,
    zone: draggingState.zone,
    sx: draggingState.sx,
    sy: draggingState.sy,
  });
  debouncedPreview();
});

logoOverlay.addEventListener("pointerup", (ev) => {
  if (!draggingState || ev.pointerId !== draggingState.pointerId) return;
  draggingState = null;
});
logoOverlay.addEventListener("pointercancel", () => {
  draggingState = null;
});

// Fallback dragging: allow drag starting from stage (if overlay is tiny/hard to grab)
const stage = document.getElementById("stage");
stage.addEventListener("pointerdown", (ev) => {
  const product = getSelectedProduct();
  const variant = getSelectedVariant(product);
  const zone = getSelectedZone(variant);
  if (!variant || !zone) return;
  if (!currentLogoDataUrl) return;

  const m = getStageMetrics(variant);
  if (!m) return;
  const { rect, sx, sy } = m;

  const pxTpl = (ev.clientX - rect.left) / sx;
  const pyTpl = (ev.clientY - rect.top) / sy;

  const startX = Number(document.getElementById("xInput").value) || 0;
  const startY = Number(document.getElementById("yInput").value) || 0;
  const logoLeftTpl = zone.x + startX;
  const logoTopTpl = zone.y + startY;
  const offsetX = pxTpl - logoLeftTpl;
  const offsetY = pyTpl - logoTopTpl;

  stage.setPointerCapture(ev.pointerId);
  draggingState = {
    pointerId: ev.pointerId,
    sx,
    sy,
    startClientX: ev.clientX,
    startClientY: ev.clientY,
    startX,
    startY,
    zone,
    variant,
    offsetX,
    offsetY,
    rect,
  };
});

stage.addEventListener("pointermove", (ev) => {
  if (!draggingState || ev.pointerId !== draggingState.pointerId) return;
  if (draggingState.offsetX === undefined) return; // handled by overlay handler

  const { sx, sy, rect, zone, variant, offsetX, offsetY } = draggingState;
  const pxTpl = (ev.clientX - rect.left) / sx;
  const pyTpl = (ev.clientY - rect.top) / sy;

  const targetLeftTpl = pxTpl - offsetX;
  const targetTopTpl = pyTpl - offsetY;
  const newX = clampNumber(targetLeftTpl - zone.x, 0, zone.width);
  const newY = clampNumber(targetTopTpl - zone.y, 0, zone.height);

  document.getElementById("xInput").value = String(Math.round(newX));
  document.getElementById("yInput").value = String(Math.round(newY));

  updateLogoOverlayPosition({ variant, zone, sx, sy });
  debouncedPreview();
});

stage.addEventListener("pointerup", (ev) => {
  if (!draggingState || ev.pointerId !== draggingState.pointerId) return;
  draggingState = null;
});
stage.addEventListener("pointercancel", () => {
  draggingState = null;
});

async function addVariant() {
  const { productId } = getCurrentIds();
  const templateFile = document.getElementById("templateInput").files[0];
  if (!templateFile) throw new Error("Выбери шаблон товара (фото/PNG футболки)");

  const sku = document.getElementById("skuInput").value.trim();
  if (!sku) throw new Error("SKU обязателен");

  const form = new FormData();
  form.set("product_id", String(productId));
  form.set("sku", sku);
  form.set("color", document.getElementById("colorInput").value.trim() || "default");
  form.set("material", document.getElementById("materialInput").value.trim() || "default");
  form.set("width", String(Number(document.getElementById("wInput").value) || 900));
  form.set("height", String(Number(document.getElementById("hInput").value) || 900));
  form.set("template", templateFile);

  const res = await fetch("/api/admin/variants", { method: "POST", body: form });
  if (!res.ok) throw new Error(await res.text());
  await loadProducts();
}

document.getElementById("addVariantBtn").addEventListener("click", () => addVariant().catch(alert));

async function addVariantFromTemplate() {
  const { productId } = getCurrentIds();
  const templateFilename = document.getElementById("templateSelect").value;
  if (!templateFilename) throw new Error("Сначала обнови список шаблонов (Refresh) или добавь файл в media/templates");

  const sku = document.getElementById("skuInput").value.trim();
  if (!sku) throw new Error("SKU обязателен");

  const form = new FormData();
  form.set("product_id", String(productId));
  form.set("sku", sku);
  form.set("template_filename", templateFilename);
  form.set("color", document.getElementById("colorInput").value.trim() || "default");
  form.set("material", document.getElementById("materialInput").value.trim() || "default");
  form.set("width", String(Number(document.getElementById("wInput").value) || 900));
  form.set("height", String(Number(document.getElementById("hInput").value) || 900));

  const res = await fetch("/api/admin/variants/from-template", { method: "POST", body: form });
  if (!res.ok) throw new Error(await res.text());
  await loadProducts();
}

document.getElementById("addVariantFromTemplateBtn").addEventListener("click", () => addVariantFromTemplate().catch(alert));

// Keep stage aligned on resize (image reflows)
window.addEventListener("resize", () => updateStage());

loadProducts().catch(() => {});
loadTemplates().catch(() => {});
