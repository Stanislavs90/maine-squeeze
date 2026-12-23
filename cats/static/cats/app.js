(() => {
  document.documentElement.classList.add("js");
  const $ = (sel, root = document) => root.querySelector(sel);

  const post = async (form, extra = {}) => {
    const data = new FormData(form);
    for (const [k, v] of Object.entries(extra)) data.set(k, v);
    const res = await fetch(form.getAttribute("action") || location.href, {
      method: "POST", body: data, headers: { Accept: "application/json" },
    });
    if (!res.ok || res.redirected) throw new Error(res.status);
    return res.json();
  };

  document.querySelectorAll("[data-autosubmit]").forEach((f) =>
    f.addEventListener("change", () => f.submit()));
  document.querySelectorAll("[data-confirm]").forEach((f) =>
    f.addEventListener("submit", (e) => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));

  // Swiping
  const deck = $("[data-deck]");
  if (deck) {
    const cards = [...deck.querySelectorAll("[data-card]")];
    const dialog = $("[data-match]");
    let sending = false;

    const deal = () => {
      cards.forEach((c, i) => {
        c.classList.toggle("on", i === 0);
        c.classList.toggle("next", i === 1);
        c.inert = i !== 0;
      });
    };
    const refill = () => { if (!cards.length) location.reload(); };
    const tilt = (card, dx) => {
      card.style.transform = dx ? `translateX(${dx}px) rotate(${dx / 28}deg)` : "";
      $(".yes", card).style.opacity = Math.min(Math.max(dx / 90, 0), 1);
      $(".no", card).style.opacity = Math.min(Math.max(-dx / 90, 0), 1);
    };

    const choose = async (liked) => {
      const card = cards[0];
      if (!card || sending || dialog.open) return;
      sending = true;
      const hadFocus = card.contains(document.activeElement);
      tilt(card, liked ? 160 : -160);
      let result;
      try {
        result = await post($(".choose", card), { liked: liked ? "1" : "0" });
      } catch {
        tilt(card, 0);
        sending = false;
        alert("That swipe didn't save. Check your connection and try again.");
        return;
      }
      cards.shift();
      card.classList.add("gone");
      card.inert = true;
      card.style.transform = `translateX(${liked ? 120 : -120}%) rotate(${liked ? 18 : -18}deg)`;
      deal();
      $("[data-undo]").hidden = false;
      if (hadFocus && cards[0]) $(`[value="${liked ? 1 : 0}"]`, cards[0]).focus();
      sending = false;
      if (result.match) {
        $("[data-match-name]").textContent = result.match.name;
        $("[data-match-link]").href = result.match.url;
        $("[data-match-pic]").replaceChildren($(".portrait", card).cloneNode(true));
        dialog.showModal();
      } else {
        setTimeout(refill, 350);
      }
      setTimeout(() => card.remove(), 400);
    };

    deck.addEventListener("submit", (e) => {
      if (!e.target.matches(".choose")) return;
      e.preventDefault();
      choose(e.submitter?.value === "1");
    });
    document.addEventListener("keydown", (e) => {
      if (e.target.closest("input, select, textarea") || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === "ArrowRight") choose(true);
      if (e.key === "ArrowLeft") choose(false);
    });
    $("[data-match-close]").addEventListener("click", () => dialog.close());
    dialog.addEventListener("close", refill);

    let start = null;
    deck.addEventListener("pointerdown", (e) => {
      const card = e.target.closest(".card.on");
      if (!card || sending || e.button || e.target.closest("button")) return;
      start = { x: e.clientX, card };
      card.setPointerCapture(e.pointerId);
      card.classList.add("drag");
    });
    deck.addEventListener("pointermove", (e) => { if (start) tilt(start.card, e.clientX - start.x); });
    const drop = (e) => {
      if (!start) return;
      const { card, x } = start;
      const dx = e.type === "pointerup" ? e.clientX - x : 0;
      start = null;
      card.classList.remove("drag");
      if (Math.abs(dx) > 100) choose(dx > 0);
      else tilt(card, 0);
    };
    deck.addEventListener("pointerup", drop);
    deck.addEventListener("pointercancel", drop);
    deal();
  }

  // Live portrait while editing a profile
  const editor = $("[data-editor]");
  if (editor) {
    const box = $("[data-preview]");
    let photoUrl = null, turn = 0;
    const showPhoto = (src) => {
      const img = new Image();
      img.className = "portrait"; img.alt = "Your cat's photo"; img.src = src;
      box.replaceChildren(img);
    };
    editor.addEventListener("change", async (e) => {
      if (e.target.name === "photo") {
        if (photoUrl) URL.revokeObjectURL(photoUrl);
        const file = e.target.files[0];
        photoUrl = file ? URL.createObjectURL(file) : null;
        if (photoUrl) return showPhoto(photoUrl);
      } else if (!["coat", "eyes", "outfit"].includes(e.target.name) || photoUrl) return;
      const mine = ++turn;
      const data = new FormData(editor);
      const query = new URLSearchParams(["coat", "eyes", "outfit"].map((k) => [k, data.get(k)]));
      const res = await fetch(`${editor.dataset.portraitUrl}?${query}`);
      if (res.ok) {
        const svg = await res.text();
        if (mine === turn) box.innerHTML = svg; // built only from server-side tables
      }
    });
  }

  // Chat
  const thread = $("[data-thread]");
  if (thread) {
    const form = $("[data-compose]");
    const input = form.elements.body;
    const name = $(".chat h1").textContent;
    let busy = null;
    const bottom = () => { thread.scrollTop = thread.scrollHeight; };
    const load = async () => {
      const after = thread.lastElementChild?.dataset.id || 0;
      const res = await fetch(`${thread.dataset.url}?after=${after}`);
      if (!res.ok || res.redirected) return;
      const { messages } = await res.json();
      for (const m of messages) {
        const li = document.createElement("li");
        li.dataset.id = m.id;
        if (m.mine) li.className = "mine";
        const who = document.createElement("span");
        who.className = "sr";
        who.textContent = `${m.mine ? "You" : name}: `;
        li.append(who, m.body);
        thread.append(li);
      }
      if (messages.length) bottom();
    };
    // One request at a time, so a message is never added twice.
    const poll = () => (busy = (busy || Promise.resolve()).then(load).catch(() => {}));
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const text = input.value.trim();
      if (!text) return;
      const button = $("button", form);
      button.disabled = true;
      try {
        await post(form);
        input.value = "";
        await poll();
      } catch {
        alert("Your message wasn't sent. Check your connection and try again.");
      }
      button.disabled = false;
      input.focus();
    });
    setInterval(() => { if (!document.hidden) poll(); }, 4000);
    bottom();
  }
})();
