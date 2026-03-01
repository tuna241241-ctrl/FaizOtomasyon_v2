const API = "/api";

function showToast(type, title, message) {
  const c = document.getElementById("toastContainer");
  if (!c) {
    // fallback: container yoksa en azından alert
    console[type === "error" ? "error" : "log"](`[${type}] ${title}: ${message}`);
    return;
  }

  const t = document.createElement("div");
  t.className = `toast ${type}`;

  const tt = document.createElement("div");
  tt.className = "toast-title";
  tt.textContent = title || "";

  const tm = document.createElement("div");
  tm.className = "toast-msg";
  tm.textContent = message || "";

  t.appendChild(tt);
  t.appendChild(tm);
  c.appendChild(t);

  setTimeout(() => {
    t.style.opacity = "0";
    t.style.transform = "translateY(-6px)";
  }, 3200);

  setTimeout(() => {
    t.remove();
  }, 3800);
}

function toastSuccess(title, msg) { showToast("success", title, msg); }
function toastError(title, msg) { showToast("error", title, msg); }
function toastInfo(title, msg) { showToast("info", title, msg); }


const TITLES = {
  "view-home": ["Dashboard", "İşlemleri soldaki menüden yönet."],
  "view-template": ["Excel Template", "Template indir ve şablona uygun doldur."],
  "view-import": ["Excel Yükleme", "Doldurduğun Excel'i sisteme import et."],
  "view-export": ["Rapor Export", "Güncellenmiş master raporu indir."],
};

function setTitle(viewId) {
  const [t, s] = TITLES[viewId] || ["", ""];
  document.getElementById("pageTitle").textContent = t;
  document.getElementById("pageSub").textContent = s;
}

function setStatus(id, msg, isErr = false) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = msg || "";
  el.classList.toggle("err", !!isErr);
}

function setBar(id, pct) {
  const el = document.getElementById(id);
  if (el) el.style.width = `${pct}%`;
  // yüzde text
  const textEl = document.getElementById(id + "Text") || document.getElementById(id.replace("Progress", "ProgressText"));
  if (textEl) textEl.textContent = `${pct}%`;
}

function setBatchPct(pct) {
  setBar("batchProgress", pct);
  const t = document.getElementById("batchProgressText");
  if (t) t.textContent = `${pct}%`;
}

function activateView(viewId) {
  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  const view = document.getElementById(viewId);
  if (view) view.classList.add("active");

  document.querySelectorAll(".menu-item").forEach(a => a.classList.remove("active"));
  const activeLink = document.querySelector(`.menu-item[data-view="${viewId}"]`);
  if (activeLink) activeLink.classList.add("active");

  setTitle(viewId);
}

function routeFromHash() {
  const h = (location.hash || "#home").replace("#", "").trim();
  const map = {
    "home": "view-home",
    "template": "view-template",
    "import": "view-import",
    "export": "view-export",
  };
  activateView(map[h] || "view-home");
}

window.addEventListener("hashchange", routeFromHash);
document.addEventListener("DOMContentLoaded", () => {
  routeFromHash();
  checkHealth();
  refreshLastUpdated();
});

async function checkHealth() {
  const apiEl = document.getElementById("apiHealth");
  const dbEl = document.getElementById("dbHealth");

  try {
    const r = await fetch(API + "/template/download", { method: "GET" });
    if (r.ok) {
      apiEl.textContent = "OK";
      dbEl.textContent = "OK";
    } else {
      apiEl.textContent = "Hata";
      dbEl.textContent = "Bilinmiyor";
    }
  } catch (e) {
    apiEl.textContent = "Erişilemiyor";
    dbEl.textContent = "Erişilemiyor";
  }
}

/* API actions */
function downloadTemplate() {
  window.location = API + "/template/download";
  setStatus("importStatus", "Template indiriliyor...");
}

async function pollJob(jobId, barId, statusId, onDone) {
  const timer = setInterval(async () => {
    const r = await fetch(`${API}/jobs/${jobId}`);
    if (!r.ok) {
      clearInterval(timer);
      setStatus(statusId, "Job sorgusu hata.", true);
      return;
    }
    const j = await r.json();
    setBar(barId, j.progress);
    setStatus(statusId, `${j.status} - ${j.message || ""}`, j.status === "FAILED");

    if (j.status === "DONE") {
      clearInterval(timer);
      setBar(barId, 100);
      onDone && onDone(j);
    }
    if (j.status === "FAILED") {
      clearInterval(timer);
    }
  }, 700);
}


function setBarWithText(barId, textId, pct) {
  const bar = document.getElementById(barId);
  if (bar) bar.style.width = `${pct}%`;
  const t = document.getElementById(textId);
  if (t) t.textContent = `${pct}%`;
}

function setStatus(id, msg, isErr = false) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = msg || "";
  el.classList.toggle("err", !!isErr);
}

function pollJob(jobId, onUpdate) {
  const timer = setInterval(async () => {
    try {
      const r = await fetch(`${API}/jobs/${jobId}`);
      if (!r.ok) throw new Error("Job okunamadı");
      const j = await r.json();
      onUpdate && onUpdate(j);
      if (j.status === "DONE" || j.status === "FAILED") clearInterval(timer);
    } catch (e) {
      clearInterval(timer);
      toastError("Servis Hatası", "Job takip edilemedi.");
    }
  }, 700);
}


async function startImport() {

  const fileInput = document.getElementById("excelFile");
  const btn = document.getElementById("importBtn");

  if (!fileInput || !fileInput.files || fileInput.files.length === 0) {
    toastError("Eksik Dosya", "Lütfen .xlsx dosyası seçin.");
    return;
  }

  const file = fileInput.files[0];

  btn && (btn.disabled = true);
  setBarWithText("importProgress", "importProgressText", 0);
  setStatus("importStatus", "Dosya yükleniyor...");

  const fd = new FormData();
  fd.append("file", file);

  const xhr = new XMLHttpRequest();
  xhr.open("POST", `${API}/import`, true);

  // ✅ upload progress
  xhr.upload.onprogress = (evt) => {
    if (evt.lengthComputable) {
      const pct = Math.round((evt.loaded / evt.total) * 100);
      setBarWithText("importProgress", "importProgressText", pct);
    }
  };

  xhr.onload = () => {
    if (xhr.status < 200 || xhr.status >= 300) {
      btn && (btn.disabled = false);
      setStatus("importStatus", `Import başlatılamadı (HTTP ${xhr.status})`, true);
      toastError("Import Hatası", xhr.responseText || "Import başlatılamadı");
      return;
    }

    // ✅ job_id geldiyse artık backend işlemini takip et
    let j;
    try { j = JSON.parse(xhr.responseText); }
    catch {
      btn && (btn.disabled = false);
      setStatus("importStatus", "Import yanıtı parse edilemedi.", true);
      toastError("Import Hatası", "Backend JSON dönmedi.");
      return;
    }

    setStatus("importStatus", "Excel okunuyor ve kayıtlar ekleniyor...");

    pollJob(j.job_id, (job) => {
      // import için iki seçenek var:
      // 1) Upload yüzdesi kalsın, job progress'i sadece mesajda göster
      // 2) Job progress ile barı tekrar yürüt (istersen aç):
      // setBarWithText("importProgress", "importProgressText", job.progress ?? 0);

      setStatus("importStatus", `${job.status} - ${job.message || ""}`, job.status === "FAILED");

      if (job.status === "DONE") {
        btn && (btn.disabled = false);
        toastSuccess("Import Tamamlandı", job.message || "Yeni kayıtlar eklendi.");
        if (typeof refreshMeta === "function") refreshMeta();
      }

      if (job.status === "FAILED") {
        btn && (btn.disabled = false);
        toastError("Import Hatası", job.message || "Bilinmeyen hata");
      }
    });
  };

  xhr.onerror = () => {
    btn && (btn.disabled = false);
    setStatus("importStatus", "Servise ulaşılamadı.", true);
    toastError("Servise Ulaşılamadı", "Import isteği atılamadı.");
  };

  xhr.send(fd);
}


async function startBatch() {
  const btn = document.getElementById("batchBtn");
  btn && (btn.disabled = true);

  try {
    const r = await fetch("/api/batch/run", { method: "POST" });

    if (!r.ok) {
      // 500 detail'i okuyalım
      let msg = await r.text();
      try {
        const j = JSON.parse(msg);
        msg = j.detail || msg;
      } catch (_) { }
      throw new Error(msg || `Batch HTTP ${r.status}`);
    }

    const j = await r.json(); // {job_id}
    toastInfo("Batch", "Faiz hesaplamaları başladı...");

    pollJob(j.job_id, (job) => {
      setBarWithText("batchProgress", "batchProgressText", job.progress ?? 0);
      setStatus("batchStatus", `${job.status} - ${job.message || ""}`, job.status === "FAILED");

      if (job.status === "DONE") {
        btn && (btn.disabled = false);
        toastSuccess("Batch Tamamlandı", job.message || "Güncellendi.");
      }
      if (job.status === "FAILED") {
        btn && (btn.disabled = false);
        toastError("Batch Hatası", job.message || "Bilinmeyen hata");
      }
    });

  } catch (e) {
    btn && (btn.disabled = false);
    toastError("Batch Çalışmadı", String(e.message || e));
    setStatus("batchStatus", `Hata: ${String(e.message || e)}`, true);
  }
}

async function startExport() {
  document.getElementById("exportBtn").disabled = true;
  setBar("exportProgress", 0);
  setStatus("exportStatus", "Export hazırlanıyor...");

  const r = await fetch(API + "/export", { method: "POST" });
  const j = await r.json();

  pollJob(j.job_id, "exportProgress", "exportStatus", () => {
    window.location = API + "/export/download/" + j.job_id;
    document.getElementById("exportBtn").disabled = false;
  });
}

async function refreshMeta() {
  try {
    const r = await fetch(`${API}/meta/dashboard`);
    if (!r.ok) return;
    const j = await r.json();

    const el = document.getElementById("lastBatchRunText");
    if (el) {
      el.textContent = j.last_batch_run_at
        ? new Date(j.last_batch_run_at).toLocaleString("tr-TR")
        : "Henüz çalışmadı";
    }
  } catch (e) { }
}

async function refreshLastUpdated() {
  const el = document.getElementById("lastUpdatedText");
  if (!el) return;

  try {
    const r = await fetch(API + "/meta/last-reported");
    const j = await r.json();
    if (j.last_reported_date) {
      const d = new Date(j.last_reported_date);
      el.textContent = d.toLocaleDateString("tr-TR", { year: "numeric", month: "long", day: "2-digit" });
    } else {
      el.textContent = "Henüz batch çalışmadı";
    }
  } catch (e) {
    el.textContent = "Okunamadı";
  }
}
