/* ==========================================================================
   Employee Attrition Analysis — Interactive Offline Dashboard Controller
   Pure Vanilla JS + Native SVG Visualizations (Zero External Dependencies)
   ========================================================================== */

(function () {
  "use strict";

  const COLORS = {
    navy: "#1E3A8A",
    navyLight: "#3B82F6",
    purple: "#7C3AED",
    purpleSoft: "#8B5CF6",
    indigo: "#4F46E5",
    slate: "#64748B",
    grid: "#E2E8F0",
    text: "#1E293B",
    muted: "#64748B",
  };

  const AGE_ORDER = ["18-24", "25-34", "35-44", "45-54", "55-60"];
  const SALARY_ORDER = ["Low (<$3.5k)", "Mid ($3.5k-$7k)", "High ($7k-$12k)", "Executive ($12k+)"];
  const TENURE_ORDER = ["0-2 yrs", "3-5 yrs", "6-10 yrs", "11+ yrs"];

  let allEmployees = [];
  let payload = null;

  const els = {
    dept: document.getElementById("filter-department"),
    gender: document.getElementById("filter-gender"),
    role: document.getElementById("filter-jobrole"),
    ageGroup: document.getElementById("filter-agegroup"),
    resetBtn: document.getElementById("reset-filters-btn"),
    exportBtn: document.getElementById("export-csv-btn"),
    filterPill: document.getElementById("active-filter-pill"),
    tooltip: document.getElementById("svg-tooltip"),
    sidebar: document.getElementById("sidebar"),
    menuBtn: document.getElementById("mobile-menu-btn"),
  };

  function init() {
    if (window.HR_DASHBOARD_DATA) {
      boot(window.HR_DASHBOARD_DATA);
    } else {
      fetch("../outputs/dashboard_data.json")
        .then((r) => r.json())
        .then(boot)
        .catch(() => {
          document.getElementById("kpi-total").textContent = "No Data";
        });
    }
  }

  function boot(data) {
    payload = data;
    allEmployees = data.employees || [];
    if (data.meta && data.meta.dataset_notice) {
      document.getElementById("dataset-notice").textContent = data.meta.dataset_notice;
    }

    populateFilterOptions();
    renderStaticInsights(data.insights || [], data.recommendations || []);
    bindEvents();
    updateDashboard();
  }

  function uniqueSorted(arr) {
    return Array.from(new Set(arr)).sort((a, b) => String(a).localeCompare(String(b)));
  }

  function populateFilterOptions() {
    const depts = uniqueSorted(allEmployees.map((e) => e.Department));
    const genders = uniqueSorted(allEmployees.map((e) => e.Gender));
    const ages = AGE_ORDER.filter((ag) => allEmployees.some((e) => e.AgeGroup === ag));

    fillSelect(els.dept, "All Departments", depts);
    fillSelect(els.gender, "All Genders", genders);
    fillSelect(els.ageGroup, "All Age Groups", ages);
    refreshRoleOptions();
  }

  function fillSelect(selectEl, allLabel, items) {
    const prev = selectEl.value;
    selectEl.innerHTML = `<option value="All">${allLabel}</option>`;
    items.forEach((item) => {
      const opt = document.createElement("option");
      opt.value = item;
      opt.textContent = item;
      selectEl.appendChild(opt);
    });
    if (prev && (prev === "All" || items.includes(prev))) {
      selectEl.value = prev;
    } else {
      selectEl.value = "All";
    }
  }

  function refreshRoleOptions() {
    const selectedDept = els.dept.value;
    const pool =
      selectedDept === "All"
        ? allEmployees
        : allEmployees.filter((e) => e.Department === selectedDept);
    const roles = uniqueSorted(pool.map((e) => e.JobRole));
    fillSelect(els.role, "All Job Roles", roles);
  }

  function getFilteredEmployees() {
    const d = els.dept.value;
    const g = els.gender.value;
    const r = els.role.value;
    const a = els.ageGroup.value;
    return allEmployees.filter((emp) => {
      if (d !== "All" && emp.Department !== d) return false;
      if (g !== "All" && emp.Gender !== g) return false;
      if (r !== "All" && emp.JobRole !== r) return false;
      if (a !== "All" && emp.AgeGroup !== a) return false;
      return true;
    });
  }

  function bindEvents() {
    els.dept.addEventListener("change", () => {
      refreshRoleOptions();
      updateDashboard();
    });
    els.gender.addEventListener("change", updateDashboard);
    els.role.addEventListener("change", updateDashboard);
    els.ageGroup.addEventListener("change", updateDashboard);

    els.resetBtn.addEventListener("click", () => {
      els.dept.value = "All";
      els.gender.value = "All";
      els.ageGroup.value = "All";
      refreshRoleOptions();
      els.role.value = "All";
      updateDashboard();
    });

    els.exportBtn.addEventListener("click", exportFilteredCSV);

    if (els.menuBtn) {
      els.menuBtn.addEventListener("click", () => {
        els.sidebar.classList.toggle("open");
      });
    }

    document.querySelectorAll(".nav-link").forEach((link) => {
      link.addEventListener("click", () => {
        document.querySelectorAll(".nav-link").forEach((n) => n.classList.remove("active"));
        link.classList.add("active");
        els.sidebar.classList.remove("open");
      });
    });
  }

  function groupAttrition(rows, keyFn, orderedKeys) {
    const map = new Map();
    rows.forEach((row) => {
      const key = keyFn(row);
      if (!map.has(key)) {
        map.set(key, { label: String(key), total: 0, left: 0, incomeSum: 0 });
      }
      const entry = map.get(key);
      entry.total += 1;
      entry.left += row.AttritionFlag;
      entry.incomeSum += row.MonthlyIncome;
    });

    let list = Array.from(map.values()).map((item) => ({
      ...item,
      rate: item.total > 0 ? Number(((item.left / item.total) * 100).toFixed(1)) : 0,
      avgIncome: item.total > 0 ? Math.round(item.incomeSum / item.total) : 0,
    }));

    if (orderedKeys) {
      const idxMap = new Map(orderedKeys.map((k, i) => [String(k), i]));
      list.sort((a, b) => (idxMap.get(a.label) ?? 99) - (idxMap.get(b.label) ?? 99));
    } else {
      list.sort((a, b) => b.rate - a.rate);
    }
    return list;
  }

  function updateDashboard() {
    const rows = getFilteredEmployees();
    const total = rows.length;
    const left = rows.reduce((acc, r) => acc + r.AttritionFlag, 0);
    const retained = total - left;
    const rate = total > 0 ? ((left / total) * 100).toFixed(2) : "0.00";
    const avgAge = total > 0 ? (rows.reduce((a, r) => a + r.Age, 0) / total).toFixed(1) : "0.0";
    const avgSal = total > 0 ? Math.round(rows.reduce((a, r) => a + r.MonthlyIncome, 0) / total) : 0;

    document.getElementById("kpi-total").textContent = total.toLocaleString();
    document.getElementById("kpi-retained-sub").textContent = `${retained.toLocaleString()} retained (${(100 - Number(rate)).toFixed(1)}%)`;
    document.getElementById("kpi-left").textContent = left.toLocaleString();
    document.getElementById("kpi-rate").textContent = `${rate}%`;
    document.getElementById("kpi-rate-sub").textContent =
      total === allEmployees.length ? "Full organization baseline" : "Filtered segment rate";
    document.getElementById("kpi-age").textContent = `${avgAge} yrs`;
    document.getElementById("kpi-salary").textContent = `$${avgSal.toLocaleString()}`;
    els.filterPill.textContent = `Showing ${total.toLocaleString()} of ${allEmployees.length.toLocaleString()} employees`;

    // Render B. Attrition Analysis
    renderVerticalBarChart(
      "chart-department",
      groupAttrition(rows, (r) => r.Department),
      [COLORS.purple, COLORS.navy, COLORS.indigo]
    );
    renderGenderChart("chart-gender", groupAttrition(rows, (r) => r.Gender));
    renderVerticalBarChart(
      "chart-agegroup",
      groupAttrition(rows, (r) => r.AgeGroup, AGE_ORDER),
      null,
      true
    );
    renderHorizontalBarChart(
      "chart-jobrole",
      groupAttrition(rows, (r) => r.JobRole)
    );

    // Render C. Employee Insights
    renderVerticalBarChart(
      "chart-salary",
      groupAttrition(rows, (r) => r.SalaryBand, SALARY_ORDER),
      [COLORS.purple, COLORS.indigo, COLORS.navy, "#1E293B"]
    );
    renderVerticalBarChart(
      "chart-overtime",
      groupAttrition(rows, (r) => r.OverTime, ["No", "Yes"]),
      [COLORS.navy, COLORS.purple]
    );

    const satMap = { 1: "1 - Low", 2: "2 - Med", 3: "3 - High", 4: "4 - V.High" };
    renderVerticalBarChart(
      "chart-jobsat",
      groupAttrition(rows, (r) => satMap[r.JobSatisfaction], ["1 - Low", "2 - Med", "3 - High", "4 - V.High"]),
      [COLORS.purple, COLORS.indigo, COLORS.navyLight, COLORS.navy]
    );

    const wlbMap = { 1: "1 - Bad", 2: "2 - Good", 3: "3 - Better", 4: "4 - Best" };
    renderVerticalBarChart(
      "chart-wlb",
      groupAttrition(rows, (r) => wlbMap[r.WorkLifeBalance], ["1 - Bad", "2 - Good", "3 - Better", "4 - Best"]),
      [COLORS.purple, COLORS.indigo, COLORS.navyLight, COLORS.navy]
    );

    renderVerticalBarChart(
      "chart-tenure",
      groupAttrition(rows, (r) => r.TenureGroup, TENURE_ORDER),
      [COLORS.purple, COLORS.indigo, COLORS.navy, "#0F172A"],
      false,
      640
    );

    renderWatchlist(rows);
  }

  function renderVerticalBarChart(containerId, items, palette, highlightMax = false, customWidth = 480) {
    const container = document.getElementById(containerId);
    if (!items.length) {
      container.innerHTML = `<div class="empty-state">No records match the current filter selection.</div>`;
      return;
    }

    const W = customWidth;
    const H = 250;
    const pad = { top: 28, right: 18, bottom: 52, left: 42 };
    const innerW = W - pad.left - pad.right;
    const innerH = H - pad.top - pad.bottom;

    const maxRate = Math.max(10, Math.ceil(Math.max(...items.map((d) => d.rate)) / 5) * 5 + 5);
    const maxValIdx = items.reduce((best, cur, idx, arr) => (cur.rate > arr[best].rate ? idx : best), 0);

    const slotW = innerW / items.length;
    const barW = Math.min(54, slotW * 0.56);

    let gridSvg = "";
    for (let t = 0; t <= 4; t++) {
      const val = (maxRate * t) / 4;
      const y = pad.top + innerH - (innerH * t) / 4;
      gridSvg += `<line x1="${pad.left}" y1="${y}" x2="${W - pad.right}" y2="${y}" stroke="${COLORS.grid}" stroke-dasharray="3,3" />`;
      gridSvg += `<text x="${pad.left - 8}" y="${y + 4}" text-anchor="end" font-size="10.5" fill="${COLORS.muted}">${val.toFixed(0)}%</text>`;
    }

    let barsSvg = "";
    items.forEach((d, i) => {
      const barH = Math.max(2, (d.rate / maxRate) * innerH);
      const x = pad.left + i * slotW + (slotW - barW) / 2;
      const y = pad.top + innerH - barH;

      let fill = COLORS.navy;
      if (palette && palette[i % palette.length]) {
        fill = palette[i % palette.length];
      } else if (highlightMax) {
        fill = i === maxValIdx ? COLORS.purple : COLORS.navy;
      }

      const labelShort = d.label.length > 16 ? d.label.slice(0, 15) + "…" : d.label;

      barsSvg += `
        <g class="svg-bar" data-tip="${escapeAttr(d.label)}: <b>${d.rate}%</b> attrition (${d.left}/${d.total} employees)">
          <rect x="${x}" y="${y}" width="${barW}" height="${barH}" rx="6" fill="${fill}" />
          <text x="${x + barW / 2}" y="${y - 7}" text-anchor="middle" font-size="11" font-weight="700" fill="${COLORS.text}">${d.rate}%</text>
          <text x="${x + barW / 2}" y="${pad.top + innerH + 17}" text-anchor="middle" font-size="10.5" font-weight="600" fill="${COLORS.text}">${escapeHtml(labelShort)}</text>
          <text x="${x + barW / 2}" y="${pad.top + innerH + 31}" text-anchor="middle" font-size="9.5" fill="${COLORS.muted}">${d.left}/${d.total}</text>
        </g>
      `;
    });

    container.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img">${gridSvg}${barsSvg}</svg>`;
    attachTooltips(container);
  }

  function renderHorizontalBarChart(containerId, items) {
    const container = document.getElementById(containerId);
    if (!items.length) {
      container.innerHTML = `<div class="empty-state">No records match the current filter selection.</div>`;
      return;
    }

    const rowH = 26;
    const W = 500;
    const pad = { top: 10, right: 64, bottom: 20, left: 158 };
    const H = pad.top + pad.bottom + items.length * rowH;
    const innerW = W - pad.left - pad.right;
    const maxRate = Math.max(10, Math.max(...items.map((d) => d.rate)) * 1.15);

    let rowsSvg = "";
    items.forEach((d, i) => {
      const y = pad.top + i * rowH;
      const barW = Math.max(3, (d.rate / maxRate) * innerW);
      const fill = d.rate >= 20 ? COLORS.purple : COLORS.navy;
      rowsSvg += `
        <g class="svg-bar" data-tip="${escapeAttr(d.label)}: <b>${d.rate}%</b> (${d.left}/${d.total}), Avg Pay $${d.avgIncome.toLocaleString()}">
          <text x="${pad.left - 8}" y="${y + 15}" text-anchor="end" font-size="10.8" font-weight="600" fill="${COLORS.text}">${escapeHtml(d.label)}</text>
          <rect x="${pad.left}" y="${y + 4}" width="${innerW}" height="15" rx="4" fill="#F1F5F9" />
          <rect x="${pad.left}" y="${y + 4}" width="${barW}" height="15" rx="4" fill="${fill}" />
          <text x="${pad.left + barW + 6}" y="${y + 15}" font-size="10.5" font-weight="700" fill="${COLORS.text}">${d.rate}% (${d.left}/${d.total})</text>
        </g>
      `;
    });

    container.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img">${rowsSvg}</svg>`;
    attachTooltips(container);
  }

  function renderGenderChart(containerId, items) {
    const container = document.getElementById(containerId);
    if (!items.length) {
      container.innerHTML = `<div class="empty-state">No records match the current filter selection.</div>`;
      return;
    }

    // Donut of workforce share + side rate bars
    const total = items.reduce((a, b) => a + b.total, 0);
    const W = 480;
    const H = 240;
    const cx = 105;
    const cy = 120;
    const r = 68;
    const circ = 2 * Math.PI * r;

    let offset = 0;
    let slicesSvg = "";
    const palette = [COLORS.navy, COLORS.purple, COLORS.indigo];

    items.forEach((d, i) => {
      const frac = total > 0 ? d.total / total : 0;
      const dash = frac * circ;
      const color = palette[i % palette.length];
      slicesSvg += `
        <circle class="svg-bar" cx="${cx}" cy="${cy}" r="${r}" fill="transparent"
          stroke="${color}" stroke-width="26"
          stroke-dasharray="${dash} ${circ - dash}"
          stroke-dashoffset="${-offset}"
          transform="rotate(-90 ${cx} ${cy})"
          data-tip="${escapeAttr(d.label)}: ${d.total} employees (${(frac * 100).toFixed(1)}% share), <b>${d.rate}%</b> attrition" />
      `;
      offset += dash;
    });

    let barsSvg = "";
    const barBaseX = 225;
    const barMaxW = 195;
    const maxRate = Math.max(15, Math.max(...items.map((d) => d.rate)) * 1.25);

    items.forEach((d, i) => {
      const y = 58 + i * 74;
      const w = Math.max(4, (d.rate / maxRate) * barMaxW);
      const color = palette[i % palette.length];
      barsSvg += `
        <g class="svg-bar" data-tip="${escapeAttr(d.label)}: <b>${d.rate}%</b> attrition (${d.left} left / ${d.total} total)">
          <text x="${barBaseX}" y="${y}" font-size="12" font-weight="700" fill="${COLORS.text}">${escapeHtml(d.label)} Attrition Rate</text>
          <rect x="${barBaseX}" y="${y + 8}" width="${barMaxW}" height="18" rx="6" fill="#F1F5F9" />
          <rect x="${barBaseX}" y="${y + 8}" width="${w}" height="18" rx="6" fill="${color}" />
          <text x="${barBaseX}" y="${y + 42}" font-size="11" font-weight="600" fill="${COLORS.muted}">${d.rate}% (${d.left} of ${d.total} left)</text>
        </g>
      `;
    });

    const centerText = `
      <text x="${cx}" y="${cy - 3}" text-anchor="middle" font-size="17" font-weight="800" fill="${COLORS.text}">${total.toLocaleString()}</text>
      <text x="${cx}" y="${cy + 14}" text-anchor="middle" font-size="10.5" fill="${COLORS.muted}">Employees</text>
    `;

    container.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img">${slicesSvg}${centerText}${barsSvg}</svg>`;
    attachTooltips(container);
  }

  function renderStaticInsights(insights, recommendations) {
    const grid = document.getElementById("insights-grid");
    grid.innerHTML = insights
      .map(
        (ins) => `
      <article class="insight-card">
        <div class="insight-top">
          <span class="insight-cat">${escapeHtml(ins.category)}</span>
          <span class="insight-metric">${escapeHtml(ins.metric)}</span>
        </div>
        <h4>${escapeHtml(ins.title)}</h4>
        <p>${escapeHtml(ins.detail)}</p>
      </article>
    `
      )
      .join("");

    const tbody = document.getElementById("recommendations-tbody");
    tbody.innerHTML = recommendations
      .map((rec) => {
        const cls = rec.priority === "High" ? "badge-high" : "badge-medium";
        return `
          <tr>
            <td><span class="badge ${cls}">${escapeHtml(rec.priority)}</span></td>
            <td><strong>${escapeHtml(rec.target)}</strong></td>
            <td>${escapeHtml(rec.action)}</td>
            <td>${escapeHtml(rec.expected_impact)}</td>
          </tr>
        `;
      })
      .join("");
  }

  function renderWatchlist(rows) {
    const highRisk = rows
      .filter((r) => r.RiskScore >= 3)
      .sort((a, b) => b.RiskScore - a.RiskScore || a.MonthlyIncome - b.MonthlyIncome);

    document.getElementById("watchlist-count-tag").textContent = `${highRisk.length} Employees (>=3 Risk Signals)`;
    const tbody = document.getElementById("watchlist-tbody");
    if (!highRisk.length) {
      tbody.innerHTML = `<tr><td colspan="10" class="empty-state">No high-risk employees in the current filter selection.</td></tr>`;
      return;
    }

    tbody.innerHTML = highRisk
      .slice(0, 20)
      .map((emp) => {
        const attBadge =
          emp.Attrition === "Yes"
            ? `<span class="badge badge-high">Yes</span>`
            : `<span class="badge badge-stay">No</span>`;
        return `
          <tr>
            <td><strong>${escapeHtml(emp.EmployeeID)}</strong></td>
            <td>${escapeHtml(emp.Department)}</td>
            <td>${escapeHtml(emp.JobRole)}</td>
            <td>${emp.Age}</td>
            <td>$${emp.MonthlyIncome.toLocaleString()}</td>
            <td>${emp.YearsAtCompany}</td>
            <td>${escapeHtml(emp.OverTime)}</td>
            <td>${emp.JobSatisfaction}/4</td>
            <td><strong>${emp.RiskScore}/5</strong></td>
            <td>${attBadge}</td>
          </tr>
        `;
      })
      .join("");
  }

  function attachTooltips(container) {
    const targets = container.querySelectorAll("[data-tip]");
    targets.forEach((el) => {
      el.addEventListener("mouseenter", (e) => {
        els.tooltip.innerHTML = el.getAttribute("data-tip");
        els.tooltip.classList.add("visible");
        moveTooltip(e);
      });
      el.addEventListener("mousemove", moveTooltip);
      el.addEventListener("mouseleave", () => {
        els.tooltip.classList.remove("visible");
      });
    });
  }

  function moveTooltip(e) {
    els.tooltip.style.left = `${e.clientX}px`;
    els.tooltip.style.top = `${e.clientY - 10}px`;
  }

  function exportFilteredCSV() {
    const rows = getFilteredEmployees();
    if (!rows.length) return;
    const headers = Object.keys(rows[0]);
    const csvLines = [
      headers.join(","),
      ...rows.map((r) => headers.map((h) => JSON.stringify(r[h] ?? "")).join(",")),
    ];
    const blob = new Blob([csvLines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "filtered_employee_attrition.csv";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function escapeAttr(str) {
    return escapeHtml(str).replace(/'/g, "&#39;");
  }

  document.addEventListener("DOMContentLoaded", init);
})();
