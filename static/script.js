/* ── State ── */
let ttsEnabled = true;
let isRecording = false;
let recognition = null;
const synth = window.speechSynthesis;

/* ── Init ── */
document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("welcome-ts").textContent = now();
  initParticles();
  initSpeechRecognition();
});

/* ── Canvas Particles ── */
function initParticles() {
  const canvas = document.getElementById("particles");
  const ctx = canvas.getContext("2d");
  let W, H, dots = [];

  function resize() {
    W = canvas.width  = window.innerWidth;
    H = canvas.height = window.innerHeight;
  }
  resize();
  window.addEventListener("resize", resize);

  for (let i = 0; i < 55; i++) {
    dots.push({
      x: Math.random() * window.innerWidth,
      y: Math.random() * window.innerHeight,
      r: Math.random() * 1.5 + 0.4,
      vx: (Math.random() - 0.5) * 0.3,
      vy: (Math.random() - 0.5) * 0.3,
      a: Math.random() * 0.5 + 0.1,
      c: Math.random() > 0.5 ? "59,130,246" : "99,102,241",
    });
  }

  function draw() {
    ctx.clearRect(0, 0, W, H);
    dots.forEach(d => {
      d.x += d.vx; d.y += d.vy;
      if (d.x < 0) d.x = W; if (d.x > W) d.x = 0;
      if (d.y < 0) d.y = H; if (d.y > H) d.y = 0;
      ctx.beginPath();
      ctx.arc(d.x, d.y, d.r, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(${d.c},${d.a})`;
      ctx.fill();
    });
    // Draw connecting lines between nearby dots
    for (let i = 0; i < dots.length; i++) {
      for (let j = i + 1; j < dots.length; j++) {
        const dx = dots[i].x - dots[j].x;
        const dy = dots[i].y - dots[j].y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < 120) {
          ctx.beginPath();
          ctx.moveTo(dots[i].x, dots[i].y);
          ctx.lineTo(dots[j].x, dots[j].y);
          ctx.strokeStyle = `rgba(99,102,241,${0.06 * (1 - dist / 120)})`;
          ctx.lineWidth = 0.6;
          ctx.stroke();
        }
      }
    }
    requestAnimationFrame(draw);
  }
  draw();
}

/* ── Send message ── */
async function sendMessage() {
  const input = document.getElementById("userInput");
  const text = input.value.trim();
  if (!text) return;

  appendMessage("user", text);
  input.value = "";
  autoResize(input);
  setLoading(true);

  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    appendMessage("bot", data.response);
    if (ttsEnabled) speak(data.response);
  } catch (err) {
    appendMessage("bot", `Sorry, something went wrong: ${err.message}`, true);
  } finally {
    setLoading(false);
  }
}

function sendQuick(text) {
  document.getElementById("userInput").value = text;
  sendMessage();
}

/* ── Append message ── */
function appendMessage(role, text, isError = false) {
  const container = document.getElementById("messages");
  const div = document.createElement("div");
  div.className = `msg ${role}`;

  // Avatar
  const av = document.createElement("div");
  av.className = `msg-avatar ${role === "bot" ? "bot-av" : "user-av"}`;
  av.innerHTML = role === "bot"
    ? `<svg viewBox="0 0 24 24" fill="none" width="18"><rect x="3" y="7" width="18" height="13" rx="3" stroke="white" stroke-width="1.8"/><circle cx="9" cy="13" r="1.5" fill="white"/><circle cx="15" cy="13" r="1.5" fill="white"/><path d="M9 4 L9 7 M15 4 L15 7" stroke="white" stroke-width="1.8" stroke-linecap="round"/></svg>`
    : `<svg viewBox="0 0 24 24" fill="none" width="18"><circle cx="12" cy="8" r="4" stroke="white" stroke-width="1.8"/><path d="M4 20c0-4 3.6-7 8-7s8 3 8 7" stroke="white" stroke-width="1.8" stroke-linecap="round"/></svg>`;

  // Body
  const body = document.createElement("div");
  body.className = "msg-body";

  const bubble = document.createElement("div");
  bubble.className = `bubble ${role === "bot" ? "bot-bubble" : "user-bubble"}${isError ? " error" : ""}`;
  bubble.innerHTML = formatText(text);

  const ts = document.createElement("span");
  ts.className = "ts";
  ts.textContent = now();

  body.appendChild(bubble);
  body.appendChild(ts);
  div.appendChild(av);
  div.appendChild(body);
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
}

/* ── Format text ── */
function formatText(text) {
  return text
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.*?)\*/g, "<em>$1</em>")
    .replace(/`(.*?)`/g, "<code>$1</code>")
    .replace(/\n\n/g, "</p><p>")
    .replace(/\n/g, "<br>")
    .replace(/^/, "<p>")
    .replace(/$/, "</p>");
}

/* ── Loading ── */
function setLoading(on) {
  document.getElementById("typingRow").style.display = on ? "flex" : "none";
  document.getElementById("sendBtn").disabled = on;
  if (on) document.getElementById("messages").scrollTop = 99999;
}

/* ── Clear chat ── */
function clearChat() {
  const c = document.getElementById("messages");
  c.innerHTML = "";
  appendMessage("bot", "Chat cleared. How can I help you today?");
}

/* ── Sidebar toggle (mobile) ── */
function toggleSidebar() {
  document.getElementById("sidebar").classList.toggle("open");
}

/* ── Keyboard ── */
function handleKey(e) {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); }
}

/* ── Auto-resize textarea ── */
function autoResize(el) {
  el.style.height = "auto";
  el.style.height = Math.min(el.scrollHeight, 140) + "px";
}

/* ── TTS ── */
function toggleTTS() {
  ttsEnabled = !ttsEnabled;
  const btn = document.getElementById("ttsBtn");
  btn.classList.toggle("muted", !ttsEnabled);
  if (!ttsEnabled) synth.cancel();
}

function speak(text) {
  if (!synth) return;
  synth.cancel();
  const clean = text.replace(/<[^>]+>/g, "").substring(0, 500);
  const utt = new SpeechSynthesisUtterance(clean);
  utt.rate = 0.95; utt.pitch = 1; utt.volume = 1;
  const voices = synth.getVoices();
  const pick = voices.find(v => /Google|Natural|Samantha|Karen/i.test(v.name) && v.lang.startsWith("en"));
  if (pick) utt.voice = pick;
  synth.speak(utt);
}

/* ── Voice input ── */
function initSpeechRecognition() {
  const SR = (/** @type {any} */ (window)).SpeechRecognition || (/** @type {any} */ (window)).webkitSpeechRecognition;
  if (!SR) return;
  recognition = new SR();
  recognition.lang = "en-US";
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;
  recognition.onresult = (e) => {
    const t = e.results[0][0].transcript;
    document.getElementById("userInput").value = t;
    autoResize(document.getElementById("userInput"));
    sendMessage();
  };
  recognition.onend = stopRecording;
  recognition.onerror = stopRecording;
}

function toggleVoice() {
  if (!recognition) { alert("Voice input requires Chrome or Edge."); return; }
  isRecording ? stopRecording() : startRecording();
}

function startRecording() {
  isRecording = true;
  recognition.start();
  document.getElementById("micBtn").classList.add("recording");
}

function stopRecording() {
  isRecording = false;
  try { recognition.stop(); } catch (_) {}
  document.getElementById("micBtn").classList.remove("recording");
}

/* ── Helpers ── */
function now() {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}
