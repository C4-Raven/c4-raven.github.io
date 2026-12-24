// Self-host guide: copy buttons, click-to-enlarge pictures, "you are here" in the contents.
(() => {
  document.querySelectorAll('.cmd').forEach(box => {
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'copy'; b.textContent = 'Copy';
    b.addEventListener('click', async () => {
      const code = box.querySelector('code');
      try { await navigator.clipboard.writeText(code.textContent); b.textContent = 'Copied'; }
      catch { const r = document.createRange(); r.selectNodeContents(code); const s = getSelection(); s.removeAllRanges(); s.addRange(r); b.textContent = 'Selected'; }
      setTimeout(() => { b.textContent = 'Copy'; }, 1800);
    });
    box.append(b);
  });

  const links = [...document.querySelectorAll('a.zoom')];
  if (window.HTMLDialogElement && links.length) {
    const d = document.createElement('dialog');
    d.className = 'viewer'; d.setAttribute('aria-label', 'Enlarged picture');
    d.innerHTML = '<img alt=""><p></p><div><button type="button" data-go="-1">Previous</button><button type="button" data-go="1">Next</button><button type="button" data-close>Close</button></div>';
    document.body.append(d);
    const img = d.querySelector('img'), text = d.querySelector('p');
    let at = 0;
    const show = i => {
      at = (i + links.length) % links.length;
      const small = links[at].querySelector('img');
      img.src = links[at].href; img.alt = small.alt; text.textContent = small.alt;
    };
    links.forEach((a, i) => a.addEventListener('click', ev => {
      // On a phone, open the picture itself so it can be pinched to zoom
      if (ev.ctrlKey || ev.metaKey || ev.shiftKey || innerWidth <= 700) return;
      ev.preventDefault(); show(i); d.showModal();
    }));
    d.addEventListener('click', ev => {
      if (ev.target.dataset.go) show(at + Number(ev.target.dataset.go));
      else if (ev.target !== text) d.close();
    });
    d.addEventListener('keydown', ev => {
      if (ev.key === 'ArrowRight') show(at + 1);
      if (ev.key === 'ArrowLeft') show(at - 1);
    });
    d.addEventListener('close', () => links[at].focus({ preventScroll: true }));
  }

  // A link to a folded section also opens it
  const unfold = () => { const t = location.hash && document.getElementById(location.hash.slice(1)); if (t && t.tagName === 'DETAILS') { t.open = true; t.scrollIntoView(); } };
  addEventListener('hashchange', unfold); unfold();

  const box = document.querySelector('.toc-side details');
  if (box && matchMedia('(max-width: 900px)').matches) box.open = false;
  const toc = [...document.querySelectorAll('.toc-side a')];
  const heads = toc.map(a => document.getElementById(a.hash.slice(1)));
  let queued = false;
  const mark = () => {
    queued = false;
    let n = -1;
    heads.forEach((h, i) => { if (h && h.getBoundingClientRect().top < 140) n = i; });
    toc.forEach((a, i) => i === n ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
  };
  addEventListener('scroll', () => { if (!queued) { queued = true; requestAnimationFrame(mark); } }, { passive: true });
  mark();
})();
