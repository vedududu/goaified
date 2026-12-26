// The living halo and the map of the agent beside it.
export default function ({ parentElement }) {
  const canvas = parentElement.querySelector("canvas");
  if (canvas.stop) return canvas.stop;  // the page refreshed: it stays alive

  const pen = canvas.getContext("2d"), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const dust = Array.from({ length: 760 }, (_, i) => ({
    angle: Math.random() * 6.283, drift: (Math.random() + Math.random() + Math.random() - 1.5) * 0.12, size: 0.5 + Math.random() * 1.2,
    speed: 0.6 + Math.random() * 0.8, tone: Math.random(), shell: i % 5 === 0 }));
  let frame = 0, time = 0, before = performance.now(), voice = 0, thought = 0, lookX = 0, lookY = 0, aimX = 0, aimY = 0, thinking = false;

  const notice = (event) => {  // it turns a little towards the pointer
    const box = canvas.getBoundingClientRect();
    aimX = Math.max(-1, Math.min(1, (event.clientX - box.left - box.width / 2) / 700));
    aimY = Math.max(-1, Math.min(1, (event.clientY - box.top - box.height / 2) / 500));
  };
  window.addEventListener("pointermove", notice);

  // Python writes each new state of the map into a hidden element. Only what changed is updated,
  // so the lights along the lines keep moving without a jump.
  const view = parentElement.querySelector(".view");
  let shown = "";
  const watch = setInterval(() => {
    const state = document.querySelector(".flow-source")?.textContent;
    if (!state || state === shown) return;
    shown = state;
    const fresh = document.createElement("template");
    fresh.innerHTML = state;  // written by flow.py, which escapes everything that isn't its own
    thinking = !!fresh.content.querySelector(".live");
    const next = [...fresh.content.querySelectorAll("g")], now = [...view.querySelectorAll("g")];
    if (next.length !== now.length) { view.replaceChildren(fresh.content); return; }
    view.querySelector(".status").replaceWith(fresh.content.querySelector(".status"));
    now.forEach((group, i) => {
      group.setAttribute("class", next[i].getAttribute("class"));
      for (const part of ["title", ".mark"]) {
        if (next[i].querySelector(part)) group.querySelector(part).textContent = next[i].querySelector(part).textContent;
      }
    });
  }, 40);

  const draw = (now) => {
    const passed = Math.min(0.05, (now - before) / 1000); before = now;
    const wide = canvas.clientWidth, tall = canvas.clientHeight, sharp = Math.min(2, devicePixelRatio || 1);
    if (canvas.width !== Math.round(wide * sharp)) { canvas.width = Math.round(wide * sharp); canvas.height = Math.round(tall * sharp); }
    voice += ((window.helpdeskLevel || 0) - voice) * 0.28;
    thought += ((thinking ? 1 : 0) - thought) * 0.05;
    time += passed * (0.45 + thought * 1.5 + voice * 0.9);
    lookX += (aimX - lookX) * 0.04; lookY += (aimY - lookY) * 0.04;

    const breath = Math.sin(now / 1900) * 0.6 + Math.sin(now / 3100) * 0.4;  // two rhythms, so it never repeats exactly
    const size = Math.min(wide * 0.36, tall * 0.42) * (0.9 + breath * 0.035 + voice * 0.2);
    const midX = wide / 2 + lookX * 7, midY = tall / 2 + lookY * 5 + breath * 1.6;
    const lean = -0.12 + lookX * 0.22 + Math.sin(time * 0.5) * 0.06, open = 0.42 + lookY * 0.1 + thought * 0.24 + voice * 0.34;

    pen.setTransform(sharp, 0, 0, sharp, 0, 0);
    pen.clearRect(0, 0, wide, tall);
    pen.globalCompositeOperation = "lighter";
    const glow = pen.createRadialGradient(midX, midY, 0, midX, midY, size * 1.3);
    glow.addColorStop(0, `rgba(255,226,175,${0.30 + voice * 0.55 + thought * 0.12 + breath * 0.05})`);
    glow.addColorStop(0.22, `rgba(255,170,70,${0.13 + voice * 0.28})`);
    glow.addColorStop(0.6, `rgba(90,170,225,${0.07 + thought * 0.1 + voice * 0.06})`);
    glow.addColorStop(1, "rgba(0,0,0,0)");
    pen.fillStyle = glow;
    pen.fillRect(0, 0, wide, tall);

    for (const grain of dust) {
      const angle = grain.angle + time * grain.speed * 0.35;
      const wave = Math.sin(angle * 3 + time * 2.3) * 0.5 + Math.sin(angle * 5 - time * 3.1) * 0.3 + Math.sin(angle * 9 + time * 5) * 0.2;
      const reach = size * (1 + grain.drift * (1 + voice * 1.6 + thought * 0.7) + wave * (0.025 + voice * 0.2 + thought * 0.05)) * (grain.shell ? 0.62 + voice * 0.12 : 1);
      const flat = grain.shell ? 1 - open * 0.45 : open;
      const x = Math.cos(angle) * reach, y = Math.sin(angle) * reach * flat;
      const near = 0.6 + 0.4 * Math.sin(angle);  // the front is brighter than the back
      pen.fillStyle = grain.shell ? `rgba(${120 + grain.tone * 50},205,255,${(0.10 + thought * 0.4 + voice * 0.3) * near})`
        : `rgba(255,${175 + grain.tone * 65},${90 + grain.tone * 110},${(0.42 + voice * 0.5) * near})`;
      pen.beginPath();
      pen.arc(midX + x * Math.cos(lean) - y * Math.sin(lean), midY + x * Math.sin(lean) + y * Math.cos(lean), grain.size * (1 + voice * 0.5), 0, 6.283);
      pen.fill();
    }
    if (!calm) frame = requestAnimationFrame(draw);
  };
  frame = requestAnimationFrame(draw);
  return canvas.stop = () => {
    cancelAnimationFrame(frame); clearInterval(watch); window.removeEventListener("pointermove", notice); canvas.stop = null;
  };
}
