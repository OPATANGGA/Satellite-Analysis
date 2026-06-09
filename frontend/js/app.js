/* ===== ระบบวิเคราะห์ข้อมูลเมฆจากดาวเทียม - ตรรกะฝั่งหน้าเว็บ ===== */

const els = {
  provider: document.getElementById("provider"),
  surface: document.getElementById("surface"),
  refresh: document.getElementById("refresh"),
  status: document.getElementById("status"),
  result: document.getElementById("result"),
  satImage: document.getElementById("satImage"),
  hotspot: document.getElementById("hotspot"),
  liveBadge: document.getElementById("liveBadge"),
  sceneMeta: document.getElementById("sceneMeta"),
  legend: document.getElementById("legend"),
  domType: document.getElementById("domType"),
  domTypeIntl: document.getElementById("domTypeIntl"),
  maxHeight: document.getElementById("maxHeight"),
  minTemp: document.getElementById("minTemp"),
  cloudCover: document.getElementById("cloudCover"),
  distribution: document.getElementById("distribution"),
};

// คำอธิบายสีในแผนผัง (สอดคล้องกับ colormap ฝั่ง backend)
const LEGEND = [
  { color: "#3c3c3c", label: "ท้องฟ้าโปร่ง" },
  { color: "#145aaa", label: "เมฆชั้นกลาง" },
  { color: "#1ea078", label: "เมฆชั้นสูง" },
  { color: "#f0dc3c", label: "ก่อตัวแนวตั้ง" },
  { color: "#e65a28", label: "คิวมูโลนิมบัส" },
  { color: "#9628a0", label: "พายุรุนแรง" },
];

/** จัดรูปแบบตัวเลขแบบมีลูกน้ำ */
function fmt(num) {
  return Number(num).toLocaleString("th-TH");
}

/** กำหนดข้อความสถานะ */
function setStatus(message, type = "") {
  els.status.textContent = message;
  els.status.className = "status-bar" + (type ? " " + type : "");
}

/** สร้างคำอธิบายสี (legend) */
function renderLegend() {
  els.legend.innerHTML = LEGEND.map(
    (l) =>
      `<span class="legend-item"><span class="legend-swatch" style="background:${l.color}"></span>${l.label}</span>`
  ).join("");
}

/** แสดงผลการวิเคราะห์ลงหน้าเว็บ */
function renderResult(data, providerName) {
  // ภาพดาวเทียม (เพิ่ม timestamp กันแคช)
  els.satImage.src = `${data.image_url}&t=${Date.now()}`;

  // ป้ายสถานะข้อมูลจริง/ตัวอย่าง
  if (data.metadata.is_live) {
    els.liveBadge.textContent = "ข้อมูลจริง (Live)";
    els.liveBadge.className = "badge live";
  } else {
    els.liveBadge.textContent = "ข้อมูลตัวอย่าง (Demo)";
    els.liveBadge.className = "badge demo";
  }

  // ตำแหน่งจุดยอดเมฆสูงสุดบนภาพ
  const cp = data.coldest_point;
  const [rows, cols] = data.grid_shape;
  els.hotspot.style.display = "block";
  els.hotspot.style.left = `${(cp.col / cols) * 100}%`;
  els.hotspot.style.top = `${(cp.row / rows) * 100}%`;

  // ข้อมูลกำกับภาพ
  const m = data.metadata;
  const observed = new Date(m.observed_at).toLocaleString("th-TH");
  els.sceneMeta.textContent = `${m.satellite} · ${m.channel} · พื้นที่: ${m.region} · เวลาบันทึก: ${observed}`;

  // การ์ดสรุป
  const dom = data.dominant_cloud;
  els.domType.textContent = dom ? dom.name_th : "ท้องฟ้าโปร่ง";
  els.domTypeIntl.textContent = dom ? dom.name_intl : "Clear Sky";
  els.maxHeight.textContent = fmt(cp.estimated_height_ft);
  els.minTemp.textContent = data.temperature.min_c.toFixed(1);
  els.cloudCover.textContent = data.cloud_cover_percent.toFixed(1) + "%";

  // ตารางการกระจายประเภทเมฆ
  els.distribution.innerHTML = data.distribution
    .map(
      (d) => `
      <div class="dist-row">
        <span class="dist-color" style="background:${d.color}"></span>
        <span class="dist-name">${d.name_th}</span>
        <span class="dist-bar-track">
          <span class="dist-bar-fill" style="width:${d.percent}%;background:${d.color}"></span>
        </span>
        <span class="dist-percent">${d.percent.toFixed(1)}%</span>
      </div>`
    )
    .join("");

  els.result.hidden = false;
}

/** เรียก API วิเคราะห์ */
async function loadAnalysis() {
  const provider = els.provider.value;
  const surface = els.surface.value || 30;

  els.refresh.disabled = true;
  setStatus("กำลังดึงและวิเคราะห์ภาพถ่ายดาวเทียมล่าสุด...", "loading");

  try {
    const url = `/api/analysis?provider=${encodeURIComponent(
      provider
    )}&surface_temp_c=${encodeURIComponent(surface)}`;
    const res = await fetch(url);
    if (!res.ok) {
      throw new Error(`เซิร์ฟเวอร์ตอบกลับสถานะ ${res.status}`);
    }
    const data = await res.json();
    renderResult(data, provider);

    const mode = data.metadata.is_live ? "ข้อมูลจริง" : "ข้อมูลตัวอย่าง";
    setStatus(`วิเคราะห์สำเร็จ (${mode}) · ปรับปรุงเมื่อ ${new Date().toLocaleTimeString("th-TH")}`);
  } catch (err) {
    setStatus("เกิดข้อผิดพลาดในการวิเคราะห์: " + err.message, "error");
  } finally {
    els.refresh.disabled = false;
  }
}

// ผูกเหตุการณ์
els.refresh.addEventListener("click", loadAnalysis);
els.provider.addEventListener("change", loadAnalysis);

// เริ่มต้น
renderLegend();
loadAnalysis();
