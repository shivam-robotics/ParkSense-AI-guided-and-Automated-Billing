const API = "";
const $ = (id) => document.getElementById(id);

function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, ch => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[ch]));
}
function showToast(message) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 2600);
}
async function requestJSON(url, options = {}) {
  const response = await fetch(API + url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Request failed");
  return data;
}
function formatTime(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
}

async function loadDashboard() {
  try {
    const [slots, summary, pricing, forecast] = await Promise.all([
      requestJSON("/slots"),
      requestJSON("/summary"),
      requestJSON("/pricing"),
      requestJSON("/forecast")
    ]);
    const occupied = slots.filter(slot => slot.occupied).length;
    $("total").textContent = summary.total_slots;
    $("occupied").textContent = occupied;
    $("available").textContent = summary.available_slots;
    $("activeVehicles").textContent = summary.active_vehicles;
    $("rate").textContent = "₹" + pricing.current_rate;
    $("occupancyPercent").textContent = "Occupancy " + summary.occupancy_percent + "%";
    $("occupancyBar").style.width = summary.occupancy_percent + "%";
    $("forecast30").textContent = forecast.forecast_30_minutes + " slots";
    $("forecast60").textContent = forecast.forecast_60_minutes + " slots";
    $("forecastLabel").textContent = forecast.label || "Moving average estimate";
    $("parking").innerHTML = slots.map(slot => `
      <article class="slot-card ${slot.occupied ? "occupied" : ""}">
        <div class="slot-symbol">P</div>
        <div class="slot-info"><b>${escapeHTML(slot.id)}</b>
          <small>${slot.occupied ? escapeHTML(slot.plate || "Vehicle parked") : "Ready for parking"}</small>
        </div>
        <span class="slot-status">${slot.occupied ? "OCCUPIED" : "AVAILABLE"}</span>
      </article>`).join("");
  } catch (error) {
    $("parking").innerHTML = `<div class="empty-state">Unable to load live parking data: ${escapeHTML(error.message)}</div>`;
  }
}

async function loadVehicles() {
  try {
    const vehicles = await requestJSON("/vehicles?status=active&limit=100");
    $("vehicleCount").textContent = vehicles.length + (vehicles.length === 1 ? " vehicle" : " vehicles");
    $("vehicleRows").innerHTML = vehicles.length ? vehicles.map(vehicle => `
      <tr>
        <td>${escapeHTML(vehicle.plate)}</td>
        <td>${escapeHTML(vehicle.slot)}</td>
        <td>${escapeHTML(formatTime(vehicle.entry_time))}</td>
        <td><span class="status-tag">PARKED</span></td>
      </tr>`).join("") : `<tr><td colspan="4" class="empty-state">No vehicles are currently parked.</td></tr>`;
  } catch (error) {
    $("vehicleRows").innerHTML = `<tr><td colspan="4" class="empty-state">${escapeHTML(error.message)}</td></tr>`;
  }
}
async function refreshAll() {
  await Promise.all([loadDashboard(), loadVehicles()]);
}

$("entryForm").addEventListener("submit", async event => {
  event.preventDefault();
  const plate = $("entryPlate").value.trim().toUpperCase();
  const message = $("entryMessage");
  message.className = "feedback";
  try {
    const result = await requestJSON("/entry", {
      method: "POST",
      body: JSON.stringify({ plate, track_id: "dashboard" })
    });
    message.textContent = `${result.plate} registered successfully. Assigned slot: ${result.assigned_slot}.`;
    $("entryForm").reset();
    showToast("Vehicle entry registered");
    await refreshAll();
  } catch (error) {
    message.textContent = error.message;
    message.classList.add("error");
  }
});




$("exitForm").addEventListener("submit", async event => {
    event.preventDefault();

    const plate = $("exitPlate").value.trim().toUpperCase();
    const message = $("exitMessage");

    message.className = "feedback";

    if (!plate) {
        message.textContent = "Please enter a vehicle number.";
        return;
    }

    try {
        // 1. Find the currently parked vehicle
        const vehicle = await requestJSON(
            "/find?plate=" + encodeURIComponent(plate)
        );

        // 2. Calculate the bill before exit
        const bill = await requestJSON(
            "/bill?plate=" + encodeURIComponent(plate)
        );

        // 3. Show bill and request confirmation
        const confirmed = window.confirm(
            "PARKSENSE - PARKING BILL\n\n" +
            "Vehicle: " + bill.plate + "\n" +
            "Parking Slot: " + bill.slot + "\n" +
            "Parking Hours: " + bill.parking_hours_demo + "\n" +
            "Rate per Hour: Rs. " + bill.rate_per_hour + "\n\n" +
            "TOTAL BILL: Rs. " + bill.total_bill + "\n\n" +
            "Confirm vehicle exit?"
        );

        // 4. Cancellation means no exit
        if (!confirmed) {
            message.textContent =
                "Exit cancelled. Vehicle remains parked.";
            return;
        }

        // 5. Exit only after confirmation
        await requestJSON("/event", {
            method: "POST",
            body: JSON.stringify({
                plate: plate,
                slot_id: vehicle.slot,
                status: "left"
            })
        });

        message.textContent =
            plate + " exited successfully. Final bill: Rs. " +
            bill.total_bill;

        $("exitForm").reset();
        showToast("Vehicle exit completed");

        await refreshAll();

    } catch (error) {
        message.textContent = error.message;
        message.classList.add("error");
    }
});

$("findForm").addEventListener("submit", async event => {
  event.preventDefault();
  const plate = $("findPlate").value.trim().toUpperCase();
  try {
    const result = await requestJSON("/find?plate=" + encodeURIComponent(plate));
    $("findResult").innerHTML = `<strong>${escapeHTML(result.plate)}</strong> is currently parked in <strong>${escapeHTML(result.slot)}</strong>.<br>Entry: ${escapeHTML(formatTime(result.entry_time))}`;
  } catch (error) {
    $("findResult").textContent = error.message;
  }
});

$("billForm").addEventListener("submit", async event => {
  event.preventDefault();
  const plate = $("billPlate").value.trim().toUpperCase();
  try {
    const bill = await requestJSON("/bill?plate=" + encodeURIComponent(plate));
    $("billResult").innerHTML = `<strong>${escapeHTML(bill.plate)}</strong> · Slot ${escapeHTML(bill.slot)}<br>Demo parking hours: ${escapeHTML(bill.parking_hours_demo)}<br>Rate per hour: ₹${escapeHTML(bill.rate_per_hour)}<br><strong>Total bill: ₹${escapeHTML(bill.total_bill)}</strong><br><small>${escapeHTML(bill.note)}</small>`;
  } catch (error) {
    $("billResult").textContent = error.message;
  }
});

$("refreshVehicles").addEventListener("click", async () => {
    const button = $("refreshVehicles");
    button.disabled = true;

    try {
        await refreshAll();
        showToast("Dashboard refreshed successfully");
    } catch (error) {
        showToast("Refresh failed: " + error.message);
    } finally {
        button.disabled = false;
    }
});

refreshAll();
setInterval(refreshAll, 3000);



const cameraFeed = document.getElementById("cameraFeed");
const cameraStatus = document.getElementById("cameraStatus");
const cameraPlaceholder = document.getElementById("cameraPlaceholder");
const cameraMessage = document.getElementById("cameraMessage");
const demoImageInput = document.getElementById("demoImageInput");
const liveModeBtn = document.getElementById("liveModeBtn");

let cameraMode = "live";
let demoImageURL = null;

cameraFeed.onload = () => {
    cameraPlaceholder.style.display = "none";
};

cameraFeed.onerror = () => {
    cameraPlaceholder.style.display = "grid";
    cameraMessage.textContent = "Waiting for camera image...";
};


async function showDemoImage(file) {
    if (!file || !file.type.startsWith("image/")) return;

    if (demoImageURL) URL.revokeObjectURL(demoImageURL);

    demoImageURL = URL.createObjectURL(file);
    cameraMode = "demo";
    cameraFeed.src = demoImageURL;

    cameraStatus.textContent = "PROCESSING DEMO";
    cameraMessage.textContent = "Detecting cars and updating parking slots...";

    try {
        const response = await fetch(
            "/demo/process?filename=" + encodeURIComponent(file.name),
            {
                method: "POST",
                headers: {
                    "Content-Type": file.type
                },
                body: file
            }
        );

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.detail || "Image processing failed");
        }

        cameraStatus.textContent = "DEMO PROCESSED";

           cameraMessage.textContent =
           result.output || "Pipeline completed, but returned no detection output.";

           await refreshAll();

          console.log("ParkSense demo detection:", result.output);

    } catch (error) {
        cameraStatus.textContent = "DETECTION FAILED";
        cameraMessage.textContent = error.message;
        console.error("Demo processing error:", error);
        alert("Demo detection failed: " + error.message);
    }
}


demoImageInput.addEventListener("change", event => {
    showDemoImage(event.target.files[0]);
});

liveModeBtn.addEventListener("click", () => {
    cameraMode = "live";
    cameraPlaceholder.style.display = "grid";
    cameraMessage.textContent = "Connecting to live camera...";
    cameraStatus.textContent = "CONNECTING";

    cameraFeed.src = "/camera/stream?refresh=" + Date.now();
});

async function updateCameraStatus() {
    if (cameraMode !== "live") return;

    try {
        const response = await fetch("/camera/status");
        const data = await response.json();

        if (data.connected) {
            cameraStatus.textContent = "CAMERA CONNECTED";
            if (!cameraFeed.src || !cameraFeed.src.includes("/camera/stream")) {
                cameraFeed.src = "/camera/stream?refresh=" + Date.now();
            }
        } else {
            cameraStatus.textContent = "WAITING FOR CAMERA";
            cameraPlaceholder.style.display = "grid";
            cameraMessage.textContent = "Connect the phone camera to start.";
        }
    } catch {
        cameraStatus.textContent = "CAMERA OFFLINE";
        cameraPlaceholder.style.display = "grid";
    }
}

updateCameraStatus();
setInterval(updateCameraStatus, 2000);
