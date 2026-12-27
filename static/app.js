var log = document.getElementById("log");
var wrap = document.getElementById("wrap");
var q = document.getElementById("q");
var send = document.getElementById("send");
var state = document.getElementById("state");
var spk = document.getElementById("spk");
var speakOn = true;
try {
  var saved = localStorage.getItem("jeeves_speak");
  if (saved === "0") { speakOn = false; }
} catch (e) {}

// Both the icon and the colour have to say which state it is in. A speaker
// that is merely dimmed reads as broken rather than muted, especially at the
// size this sits on a phone. Built from code points rather than JS unicode
// escapes: this text lives inside a Python string, which reads a surrogate
// escape as a lone surrogate and then cannot encode the page at all.
function renderSpeaker() {
  spk.textContent = speakOn ? String.fromCodePoint(0x1F50A) : String.fromCodePoint(0x1F507);
  spk.title = speakOn ? "Voice replies on - tap to silence"
                      : "Voice replies off - tap to hear them";
  spk.className = speakOn ? "on" : "off";
}
renderSpeaker();

// Install to the home screen. The service worker caches nothing; it is here
// only because a browser will not offer to install a site without one.
if ("serviceWorker" in navigator) {
  // updateViaCache none: always check sw.js itself, never a cached copy.
  navigator.serviceWorker.register("/sw.js", { updateViaCache: "none" }).then(function (reg) {
    function check() { try { reg.update(); } catch (e) {} }
    check();
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState === "visible") { check(); }
    });
    reg.addEventListener("updatefound", function () {
      var fresh = reg.installing;
      if (!fresh) { return; }
      fresh.addEventListener("statechange", function () {
        if (fresh.state === "activated") { window.location.reload(); }
      });
    });
  }).catch(function () {});
}
var voice = null;

function pickVoice() {
  if (!window.speechSynthesis) return null;
  var vs = window.speechSynthesis.getVoices() || [];
  if (!vs.length) return null;
  // Only voices the operating system synthesises locally. Several browser
  // voices (Google's, Edge's "natural" set) render in the cloud, which would
  // send the text being spoken — health records included — off the machine.
  var locals = vs.filter(function (v) { return v.localService; });
  var pool = locals.length ? locals : vs;
  var prefs = [/Google UK English Male/i, /Google UK English Female/i,
               /Microsoft (Ryan|George|Sonia|Libby|Thomas)/i,
               /en[-_]GB/i, /British/i];
  for (var i = 0; i < prefs.length; i++) {
    for (var j = 0; j < pool.length; j++) {
      if (prefs[i].test(pool[j].name) || prefs[i].test(pool[j].lang)) return pool[j];
    }
  }
  for (var k = 0; k < pool.length; k++) if (/^en/i.test(pool[k].lang)) return pool[k];
  return pool[0];
}

if (window.speechSynthesis) {
  voice = pickVoice();
  window.speechSynthesis.onvoiceschanged = function () { voice = pickVoice(); };
}

spk.addEventListener("click", function () {
  speakOn = !speakOn;
  renderSpeaker();
  try { localStorage.setItem("jeeves_speak", speakOn ? "1" : "0"); } catch (e) {}
  if (!speakOn) {
    // Stop whatever is speaking right now: the Audio element for Piper and
    // the browser engine as fallback. Cancelling only speechSynthesis left the
    // Piper audio playing, which is why muting appeared to do nothing.
    if (player) { try { player.pause(); player.currentTime = 0; } catch (e) {} }
    if (window.speechSynthesis) window.speechSynthesis.cancel();
  }
});

function browserSay(text) {
  if (!window.speechSynthesis || !text) return;
  window.speechSynthesis.cancel();
  var u = new SpeechSynthesisUtterance(text);
  u.voice = voice || pickVoice();
  u.rate = 0.94;
  u.pitch = 0.95;
  window.speechSynthesis.speak(u);
}

// One audio element for the life of the page. A reply is spoken after an
// await, by which time the tap that started it is long past, and a browser
// treats a *new* element as un-permitted and refuses to play it — which is why
// only the first reply ever spoke. Reusing one element, primed inside a real
// gesture, is what keeps the second reply and the twentieth audible.
var player = new Audio();
player.preload = "auto";
// When the reply finishes speaking, open the microphone again: that is the
// whole of the conversational loop. It is also why the recorder is stopped
// before the request is sent — he must not be recorded answering himself.
// C30: when the rest of the reply has finished synthesising, the same
// element chains to it first; the microphone reopens after the last of it.
var pendingUrl = null;
player.addEventListener("ended", function () {
  if (pendingUrl) {
    var url = pendingUrl;
    pendingUrl = null;
    player.src = url;
    var p = player.play();
    if (p && p.catch) { p.catch(function () {}); }
    return;
  }
  if (listening && CONTINUOUS) { setTimeout(listenOnce, RESUME_MS); }
});
var audioPrimed = false;
var voiceWarned = false;

function primeAudio() {
  if (audioPrimed) return;
  audioPrimed = true;
  try {
    player.src = "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAgD4AAAB9AAACABAAZGF0YQAAAAA=";
    var p = player.play();
    if (p && p.then) { p.then(function () { player.pause(); }).catch(function () {}); }
  } catch (e) {}
}

function sayFallback(text) {
  browserSay(text);
  if (listening && CONTINUOUS) { setTimeout(listenOnce, RESUME_MS); }
  if (!voiceWarned) {
    voiceWarned = true;
    add("err", "This browser blocked the spoken reply. Tap Send or the microphone " +
               "once, and the next reply will speak.");
  }
}

// C30: the first sentence goes out to Piper and plays now, while the rest
// of the reply is synthesised in the background and swapped onto the same
// element when the sentence ends. First sound after one sentence of Piper,
// not after the whole reply. The single element is not negotiable: a new
// Audio() created outside a gesture is refused, and that refusal is why
// only the first reply ever spoke.
function firstSentence(text) {
  var t = (text || "").trim();
  var at = t.search(/[.!?](\s|$)/);
  if (at < 0) { return t; }
  return t.slice(0, at + 1).trim() || t;
}

function say(text) {
  if (!speakOn || !text) return;
  // Piper on the board first: real voice, no cloud. The browser engine is a
  // fallback only, for the case where the endpoint is unavailable.
  var first = firstSentence(text);
  var rest = text.slice(first.length).trim();
  try {
    player.pause();
    if (pendingUrl) { try { URL.revokeObjectURL(pendingUrl); } catch (e) {} pendingUrl = null; }
    player.src = "/tts?text=" + encodeURIComponent(first.slice(0, 900));
    var p = player.play();
    if (p && p.catch) { p.catch(function () { sayFallback(text); }); }
    if (rest) {
      fetch("/tts?text=" + encodeURIComponent(rest.slice(0, 900)))
        .then(function (r) {
          if (!r.ok) { throw new Error("tts said " + r.status); }
          return r.blob();
        })
        .then(function (b) { pendingUrl = URL.createObjectURL(b); })
        .catch(function () { pendingUrl = null; });
    }
  } catch (e) {
    sayFallback(text);
  }
}

function add(cls, text) {
  var m = document.createElement("div");
  m.className = "m " + cls;
  var b = document.createElement("div");
  b.className = "b";
  b.textContent = text;
  m.appendChild(b);
  wrap.appendChild(m);
  log.scrollTop = log.scrollHeight;
  return b;
}

var mic = document.getElementById("mic");
var recorder = null;
var pressed = false;
var chunks = [];
var watcher = null;
var AUTOSEND = true;      // one tap: you speak, you pause, it stops and sends
// C28: how long a pause ends the recording, and how long after a reply the
// microphone reopens, are the owner's to set on the settings page. The page
// injects TIMING_DEFAULTS before this file loads; the numbers here are only
// the fallback. The end-of-turn pause is NOT to be lowered in code: he asked
// for three seconds on 2026-12-22 after 1100 cut him off mid-thought and
// 1400 was a compromise. The rule is that the number is his, not the code's.
var TIMING = window.TIMING_DEFAULTS || {};
var SILENCE_MS = TIMING.silence_ms || 3000;
// C29: dead air after the reply has finished, so shortening it costs nothing.
// The end-of-turn pause above stays at 3000.
var RESUME_MS = TIMING.resume_ms || 800;
var SPEECH_RMS = 0.006;   // above this is voice, below is room; lowered after silence was misread
var peakRms = 0;          // loudest moment of this recording, for the diagnostic
var speechMs = 0;         // how much of it was above the threshold

function stopWatcher() {
  if (watcher) {
    clearInterval(watcher.timer);
    try { watcher.ctx.close(); } catch (e) {}
    watcher = null;
  }
}

// End the recording when he stops talking, so the button is pressed once.
// It never fires before something has been said, so a stray tap simply cancels.
function watchSilence(stream) {
  var Ctx = window.AudioContext || window.webkitAudioContext;
  if (!Ctx) return;
  var ctx = new Ctx();
  var analyser = ctx.createAnalyser();
  analyser.fftSize = 2048;
  ctx.createMediaStreamSource(stream).connect(analyser);
  if (ctx.resume) { ctx.resume(); }
  var buf = new Float32Array(analyser.fftSize);
  var spoke = false, quietSince = 0;
  watcher = {
    ctx: ctx,
    timer: setInterval(function () {
      if (!recorder || recorder.state !== "recording") { stopWatcher(); return; }
      analyser.getFloatTimeDomainData(buf);
      var sum = 0;
      for (var i = 0; i < buf.length; i++) { sum += buf[i] * buf[i]; }
      var rms = Math.sqrt(sum / buf.length);
      if (rms > peakRms) { peakRms = rms; }
      // Show the level while it listens. Without this, a microphone delivering
      // silence and a microphone working perfectly look identical from outside.
      var bars = Math.min(7, Math.floor(rms * 900));
      state.textContent = "listening " +
        String.fromCharCode(0x2581 + bars).repeat(4);
      if (rms >= SPEECH_RMS) { spoke = true; speechMs += 100; quietSince = 0; return; }
      if (!spoke) { return; }
      if (!quietSince) { quietSince = Date.now(); return; }
      if (Date.now() - quietSince >= SILENCE_MS) {
        state.textContent = "transcribing...";
        recorder.stop();
      }
    }, 100)
  };
}

// Conversation mode. One tap opens the microphone; it then cycles on its own:
// listen, end after three seconds of quiet, transcribe, send, speak, listen
// again. The recorder is stopped before the request goes out, so the reply is
// never recorded, and one more tap closes the microphone for good.
var listening = false;
var emptyStreak = 0;
// Two recordings must never be open at once. The auto-restart after a reply,
// and the retry after an empty one, could both fire, and the second wiped the
// first one's audio: that is the tenth-of-a-second clip that answered "nothing
// recognised" three times straight after a perfectly good question.
var busy = false;
var userStopped = false;
// Always on, as the owner asked on 2026-12-22: one tap opens the microphone and
// it then cycles by itself, listen, send, speak, wait, listen again, and one
// more tap closes it for good. It was switched off while the tap path was being
// proved; the phantom "nothing recognised" it used to produce is now capped by
// emptyStreak. If that phantom returns, this is the line to turn back off.
var CONTINUOUS = true;
// What the microphone actually did, sent with the audio so the board can report
// it. Reading this from the outside has cost two evenings.
var traceLog = [];
function tr(msg) {
  traceLog.push(Math.round(performance.now()) + "ms " + msg);
}

function listenOnce() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    add("err", "This browser will not offer a microphone on an untrusted certificate.");
    listening = false;
    return;
  }
  tr("listenOnce, busy=" + busy);
  if (busy) { tr("dropped: busy"); return; }
  if (recorder && recorder.state === "recording") {
    // A recorder that never fired onstop used to swallow every later press.
    // Stop it, throw it away, and start a fresh one.
    tr("recorder already recording; forcing a restart");
    try { recorder.onstop = null; recorder.stop(); } catch (e) {}
    recorder = null;
    setTimeout(listenOnce, 300);
    return;
  }
  if (q.blur) { q.blur(); }
  navigator.mediaDevices.getUserMedia({ audio: true }).then(function (stream) {
    tr("microphone granted");
    if (busy) {
      stream.getTracks().forEach(function (t) { t.stop(); });
      tr("dropped after grant: busy");
      return;
    }
    busy = true;
    listening = true;
    userStopped = false;
    chunks = [];
    recorder = new MediaRecorder(stream);
    peakRms = 0; speechMs = 0;
    recorder.ondataavailable = function (e) { if (e.data && e.data.size) chunks.push(e.data); };
    recorder.onstop = function () {
      stopWatcher();
      stream.getTracks().forEach(function (t) { t.stop(); });
      mic.className = "";
      var blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
      tr("stopped, blob=" + blob.size + "B peak=" + peakRms.toFixed(3) +
         " speech=" + speechMs + "ms chunks=" + chunks.length);
      // A press with no sound in it still produces a container, just an empty
      // one. Posting that costs a round trip and the empty answer reads as a
      // failure, which is what made the microphone look as though it had
      // "freaked out" right after it had answered perfectly well.
      // A third of a second of audio is not a sentence, it is a recorder
      // opening and closing with nothing in between. Posting those three times
      // is what made the microphone look broken when it was working perfectly.
      if (blob.size < 3000) {
        busy = false;
        state.textContent = "ready";
        send.disabled = false;
        if (userStopped) {
          // He pressed stop. That is a decision, not a fault, and reporting it
          // as "nothing recognised" is how the button came to feel hostile.
          userStopped = false;
          stopListening();
          return;
        }
        emptyStreak += 1;
        if (listening && emptyStreak < 3 && CONTINUOUS) { setTimeout(listenOnce, 500); }
        else {
          stopListening();
          add("err", "Nothing reached the microphone, sir. Peak level " +
              peakRms.toFixed(3) + ". If that is zero, it is permission or a muted input.");
        }
        return;
      }
      var fd = new FormData();
      fd.append("audio", blob, "speech.webm");
      fd.append("trace", traceLog.join(" | "));
      state.textContent = "transcribing...";
      send.disabled = true;
      fetch("/stt", { method: "POST", body: fd })
        .then(function (r) {
          if (!r.ok) { throw new Error(r.status === 401 ? "session expired" : "server said " + r.status); }
          return r.json();
        })
        .then(function (d) {
          busy = false;
          state.textContent = "ready";
          send.disabled = false;
          if (d.text) {
            emptyStreak = 0;
            q.value = d.text;
            if (AUTOSEND) {
              // Straight into the send path. Whether the box happens to hold
              // focus is not something a transcript should depend on.
              sendText(d.text, true);
            } else { /* leave the keyboard closed; he can tap the box */ }
          } else {
            emptyStreak += 1;
            if (listening && emptyStreak < 3 && CONTINUOUS) {
              add("err", "Nothing recognised" + (d.error ? ": " + d.error : "") + " - listening again.");
              setTimeout(listenOnce, 800);
            } else if (listening) {
              stopListening();
              add("err", "Nothing recognised" + (d.error ? ": " + d.error : "") +
                  ". Peak level " + peakRms.toFixed(3) + ", " + speechMs + " ms of speech.");
            } else {
              add("err", "Nothing recognised" + (d.error ? ": " + d.error : "") +
                  ". Peak level " + peakRms.toFixed(3) + ", " + speechMs +
                  " ms of speech" + (peakRms < 0.004 ? " - the microphone is delivering silence, so check its permission." : " - try again, a little closer."));
            }
          }
        })
        .catch(function (err) {
          busy = false;
          state.textContent = "ready";
          send.disabled = false;
          if (String(err).indexOf("session expired") >= 0) {
            listening = false;
            mic.className = "";
            add("err", "Your session has expired, sir. Reload the page and sign in again.");
          } else {
            emptyStreak += 1;
            add("err", "Transcription failed: " + err);
            if (listening && emptyStreak < 3 && CONTINUOUS) {
              setTimeout(listenOnce, 1500);
            } else if (listening) {
              stopListening();
            }
          }
        });
    };
    recorder.start();
    tr("recorder started, state=" + recorder.state);
    mic.className = "live";
    state.textContent = "listening...";
    watchSilence(stream);
  }).catch(function (err) {
    listening = false;
    mic.className = "";
    add("err", "Microphone unavailable: " + err.message);
  });
}

function stopListening() {
  tr("stopListening");
  if (recorder && recorder.state === "recording") { userStopped = true; }
  busy = false;
  listening = false;
  mic.className = "";
  state.textContent = "ready";
  if (recorder && recorder.state === "recording") { try { recorder.stop(); } catch (e) {} }
}

mic.addEventListener("click", function () {
  primeAudio();
  pressed = true;
  // Tapping a button beside the box takes focus away and drops the keyboard.
  // Take it back inside the same gesture so he does not have to tap the box
  // again before speaking.
  tr("tap, listening=" + listening + " busy=" + busy +
     " recorder=" + (recorder ? recorder.state : "none"));
  // The recorder is the authority, not a flag. When the two disagreed, a tap
  // that should have closed the microphone did nothing, and the next tap
  // stopped fifteen seconds of silence and called it a failure.
  if (recorder && recorder.state === "recording") { stopListening(); return; }
  if (listening) { stopListening(); return; }
  listening = true;
  emptyStreak = 0;
  listenOnce();
});

// Restore the conversation from the board, so a reload is not amnesia.
fetch("/history?limit=100").then(function (r) { return r.json(); }).then(function (list) {
  if (!list || !list.length) return;
  wrap.innerHTML = "";
  list.forEach(function (m) { add(m.r === "user" ? "user" : "jeeves", m.x); });
}).catch(function () {});

function sendText(raw, isVoice) {
  var text = (raw || "").trim();
  if (!text) return;
  primeAudio();
  q.value = "";
  var userBubble = add("user", text);
  try { player.pause(); player.currentTime = 0; } catch (e) {}
  if (window.speechSynthesis) window.speechSynthesis.cancel();
  send.disabled = true;
  state.textContent = "thinking...";
  var pending = add("jeeves", "...");
  fetch("/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: text, voice: !!isVoice, pressed: pressed })
  }).then(function (r) {
    if (!r.ok) { throw new Error(r.status === 401 ? "session expired" : "server said " + r.status); }
    return r.json();
  })
    .then(function (d) {
      if (d.ignored) {
        // He was not being spoken to: take the exchange off the screen and keep
        // listening, so a remark meant for someone else leaves no trace.
        try { userBubble.parentElement.remove(); } catch (e) {}
        try { pending.parentElement.remove(); } catch (e) {}
        return;
      }
      pending.textContent = d.reply || "(no reply)";
      say(d.reply);
    })
    .catch(function (err) {
      if (String(err).indexOf("session expired") >= 0) {
        pending.textContent = "Your session has expired, sir. Reload the page and sign in again.";
        pending.parentElement.className = "m err";
      } else {
        pending.textContent = "Connection error: " + err;
        pending.parentElement.className = "m err";
      }
    })
    .finally(function () {
      send.disabled = false;
      state.textContent = "ready";
      // No q.focus() here. It raised the on-screen keyboard over the last message
      // after every reply, and he is speaking, not typing. The box takes focus
      // when he taps it, which is the only time he wants the keyboard.
      log.scrollTop = log.scrollHeight;
      // Speaking off: nothing will fire "ended", so reopen the microphone here.
      if (listening && !speakOn && CONTINUOUS) { setTimeout(listenOnce, RESUME_MS); }
      // One turn, one press. Leaving listening true made the next tap a "stop"
      // instead of a "start", which read as the microphone dying instantly.
      if (!CONTINUOUS) { listening = false; mic.className = ""; }
    });
}

document.getElementById("f").addEventListener("submit", function (e) {
  e.preventDefault();
  sendText(q.value, false);
});

// The keyboard shrinks the viewport. Follow it, so the newest reply stays visible
// instead of being covered the moment the box is tapped.
if (window.visualViewport) {
  window.visualViewport.addEventListener("resize", function () {
    log.scrollTop = log.scrollHeight;
  });
  window.visualViewport.addEventListener("scroll", function () {
    log.scrollTop = log.scrollHeight;
  });
}
