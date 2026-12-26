// The policy handbook as a book. Any part of the page can open it with:
//   window.dispatchEvent(new CustomEvent("open-policy", { detail: sectionIndex }))
export default function ({ data, parentElement }) {
  const corner = parentElement.querySelector(".corner");
  if (corner.ready) return corner.ready;  // the page refreshed: keep the book as it is

  const make = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  };
  const FIRST = 2;  // page 0 is the cover, page 1 the contents
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const book = corner.querySelector(".book"), scene = corner.querySelector(".scene"), [place, back, next, close] = corner.querySelectorAll(".controls > *");

  // ----- pages -----
  const cover = make("div", "face cover");
  cover.append(make("div", "ring"), make("b", "", "Employee Handbook"), make("span", "", data.company));
  const contents = make("div", "face contents");
  contents.append(make("h2", "", "Contents"));
  data.sections.forEach((section, i) => {
    if (i && data.sections[i - 1].title === section.title) return;
    const line = make("button");
    line.append(make("span", "", section.title), make("span", "", String(i + 1)));
    line.onclick = () => turnTo(Math.ceil((i + FIRST) / 2));
    contents.append(line);
  });
  const pages = [cover, contents, ...data.sections.map((section, i) => {
    const page = make("div", "face");
    page.append(make("div", "running-head", section.title), make("h2", "", section.section));
    section.text.split("\n\n").forEach((text) => {
      const p = make("p");
      p.append(make("mark", "", text));
      page.append(p);
    });
    page.append(make("div", "number", String(i + 1)), make("div", "ribbon"));
    return page;
  })];
  if (pages.length % 2) pages.push(make("div", "face"));

  // ----- leaves: each has a page on both sides -----
  const leaves = [];
  for (let i = 0; i < pages.length; i += 2) {
    const leaf = make("div", "leaf");
    pages[i + 1].classList.add("back");
    pages[i].append(make("div", "shade"));
    pages[i + 1].append(make("div", "shade"));
    leaf.append(pages[i], pages[i + 1]);
    leaves.push(leaf);
    book.append(leaf);
  }
  const count = leaves.length, right = corner.querySelector(".edge.right"), left = corner.querySelector(".edge.left");
  leaves[0].classList.add("lid");
  let turned = 0, busy = false, wanted = null, run = 0;

  const rest = (i, isTurned) => `translateZ(${(isTurned ? i : count - i) * 0.5}px) rotateY(${isTurned ? -180 : 0}deg)`;
  const settle = () => leaves.forEach((leaf, i) => {
    leaf.style.transform = rest(i, i < turned);
    leaf.style.visibility = Math.abs(i + 0.5 - turned) < 2.5 ? "" : "hidden";  // buried pages need no drawing
    [...leaf.children].forEach((face, side) => { face.inert = side ? i !== turned - 1 : i !== turned; });
  });
  // On a narrow screen only one page fits, so the book slides to bring left-hand pages into view.
  const shift = (page) => innerWidth <= 1060 && page % 2 ? "translateX(50%)" : "translateX(0%)";
  let reading = 0;
  const update = () => {
    right.style.transform = `scaleX(${1 - turned / count})`;
    left.style.transform = `scaleX(${turned / count})`;
    back.disabled = busy || reading <= 0;
    next.disabled = busy || reading >= FIRST + data.sections.length - 1;
    const section = data.sections[reading - FIRST];
    place.textContent = section ? `${section.title}, page ${reading - FIRST + 1}` : reading ? "Contents" : "";
  };

  async function turnTo(target, page = Math.max(0, target * 2 - 1)) {
    if (busy) {  // another source was clicked while pages were still turning
      book.getAnimations({ subtree: true }).forEach((move) => move.cancel());
      settle();
    }
    const mine = ++run, from = turned, distance = Math.abs(target - from), forward = target > from;
    const before = shift(reading);
    turned = target; reading = page; busy = true; update();
    const moves = [book.animate([{ transform: before }, { transform: shift(page) }],
      { duration: calm ? 0 : Math.min(900, 450 + distance * 60), easing: "cubic-bezier(.4,0,.2,1)", fill: "forwards" })];
    if (!calm && distance) {
      leaves.forEach((leaf) => { leaf.style.visibility = ""; });
      const spread = Math.min(1500, distance * 125);
      for (let n = 0; n < distance; n++) {
        const i = forward ? from + n : from - 1 - n, last = n === distance - 1;
        // Pages leave quickly at first, then further and further apart, so the book slows down as it lands.
        const timing = { delay: spread * (n / distance) ** 1.7, duration: last ? 1000 : 720, fill: "both", easing: last ? "cubic-bezier(.45,.05,.2,1)" : "cubic-bezier(.45,.1,.4,1)" };
        const start = rest(i, !forward), end = rest(i, forward), lift = forward ? -1 : 1;
        const middle = `translateZ(${count * 0.25 + 6}px) rotateY(-90deg) skewY(${lift * 3.5}deg)`;  // paper bends as it is pulled over
        moves.push(leaf_animate(leaves[i], [{ transform: start }, { transform: middle }, { transform: end }], timing));
        leaf_shades(leaves[i]).forEach((shade) => moves.push(shade.animate([{ opacity: 0 }, { opacity: .6 }, { opacity: 0 }], timing)));
      }
    }
    await Promise.all(moves.map((move) => move.finished.catch(() => {})));
    if (mine !== run) return false;
    settle();
    moves.slice(1).forEach((move) => move.cancel());
    busy = false; update();
    return true;
  }
  const leaf_animate = (leaf, frames, timing) => leaf.animate(frames, timing);
  const leaf_shades = (leaf) => leaf.querySelectorAll(".shade");

  // ----- opening at a source -----
  const isDocked = () => corner.classList.contains("docked");
  async function open(page) {
    if (!pages[page]) return;
    wanted?.classList.remove("found");
    const mine = wanted = pages[page];
    if (isDocked()) {
      corner.classList.remove("docked");
      document.documentElement.classList.add("book-open");  // the chat makes room
      fit();
      if (!calm) await new Promise((done) => setTimeout(done, 260));
    }
    if (await turnTo(Math.ceil(page / 2), page) && wanted === mine && page >= FIRST) {
      mine.scrollTop = 0;
      mine.classList.add("found");
    }
  }
  const fit = () => pages.forEach((page) => {  // a long section gets slightly smaller print
    page.style.fontSize = "";
    for (let size = 0.97; page.scrollHeight > page.clientHeight + 1 && size > 0.88; size -= 0.03) page.style.fontSize = `${size}em`;
  });
  const step = (by) => {
    const page = Math.min(FIRST + data.sections.length - 1, Math.max(0, innerWidth > 1060 && reading ? reading + by * 2 : reading + by));
    if (!busy) turnTo(Math.ceil(page / 2), page);
  };
  const shut = () => {
    if (isDocked()) return;
    wanted?.classList.remove("found");
    wanted = null;
    turnTo(0, 0).then((landed) => landed && corner.classList.add("docked"));
    document.documentElement.classList.remove("book-open");
  };
  back.onclick = () => step(-1);
  next.onclick = () => step(1);
  close.onclick = shut;
  scene.onclick = () => { if (isDocked()) open(1); };

  const listen = (event) => open(event.detail + FIRST);
  const keys = (event) => { if (event.key === "Escape") shut(); };
  window.addEventListener("open-policy", listen);
  window.addEventListener("keydown", keys);
  window.addEventListener("resize", fit);
  corner.showPopover();
  settle(); update();
  return corner.ready = () => {
    window.removeEventListener("open-policy", listen);
    window.removeEventListener("keydown", keys);
    window.removeEventListener("resize", fit);
    document.documentElement.classList.remove("book-open");
  };
}
