(() => {
  'use strict';

  const number = page => String(page).padStart(2, '0');

  function element(tag, className, content) {
    const node = document.createElement(tag);
    node.className = className;
    if (content !== undefined) node.textContent = content;
    return node;
  }

  function mount(holder, { getBook, showPage }) {
    let path = [1];
    let sessionBook;
    const discovered = new Set();
    holder.classList.add('story-reader');
    holder.setAttribute('aria-labelledby', 'readerTitle');

    function render(focusTitle = false) {
      const { pages } = getBook();
      const current = path[path.length - 1];
      const page = pages[current - 1];
      const ending = page.choices.length === 0;
      const endings = globalThis.ForkRoutes.analyze(pages).endings;
      for (const visited of discovered) {
        if (!endings.includes(visited)) discovered.delete(visited);
      }
      if (ending) discovered.add(current);

      const top = element('div', 'reader-top');
      const kicker = element('span', 'reader-kicker', '交互试读');
      const folio = element('span', 'reader-folio', 'P. ' + number(current));
      top.append(kicker, folio);

      const heading = element('h2', 'reader-title', page.title.trim() || '第 ' + current + ' 页');
      heading.id = 'readerTitle';
      heading.tabIndex = -1;
      const body = element('p', 'reader-body', page.body);
      const choices = element('div', 'reader-choices');
      if (ending) {
        const marker = element('span', 'reader-ending', '结局');
        marker.dataset.readerEnding = String(current);
        top.insertBefore(marker, folio);
        heading.setAttribute('aria-label', '结局，' + heading.textContent);
      }
      page.choices.forEach((choice, index) => {
        const button = element('button', 'reader-choice');
        button.type = 'button';
        button.dataset.readerChoice = String(index);
        button.dataset.to = String(choice.to);
        const label = element('span', 'reader-choice-label', choice.label.trim() || '继续阅读');
        const target = element('span', 'reader-target', '第 ' + number(choice.to) + ' 页');
        const arrow = element('span', 'reader-arrow', '→');
        arrow.setAttribute('aria-hidden', 'true');
        button.append(label, target, arrow);
        button.addEventListener('click', () => {
          path.push(choice.to);
          render(true);
        });
        choices.append(button);
      });

      const footer = element('div', 'reader-footer');
      const trail = element('div', 'reader-trail');
      trail.append(element('span', 'reader-trail-label', '阅读足迹'));
      const steps = element('span', 'reader-steps');
      steps.dataset.readerPath = '';
      const lastSteps = path.slice(-5).map(number).join(' › ');
      steps.textContent = (path.length > 5 ? '… › ' : '') + lastSteps;
      trail.append(steps);
      footer.append(trail);
      if (endings.length) {
        footer.append(element('p', 'reader-progress', '已读到 ' + discovered.size + ' / ' + endings.length + ' 个结局'));
      }
      const controls = element('div', 'reader-controls');
      const back = element('button', 'reader-back', '退回一步');
      back.type = 'button';
      back.dataset.readerBack = '';
      back.disabled = path.length === 1;
      back.addEventListener('click', () => {
        if (path.length > 1) path.pop();
        render(true);
      });
      const restart = element('button', 'reader-restart', '从头读');
      restart.type = 'button';
      restart.dataset.readerRestart = '';
      restart.addEventListener('click', () => {
        path = [1];
        render(true);
      });
      controls.append(back, restart);
      footer.append(controls);
      const intro = element('div', 'reader-intro');
      intro.append(heading);
      if (page.art !== 'none') {
        const vignette = element('span', 'reader-vignette');
        vignette.setAttribute('aria-hidden', 'true');
        vignette.innerHTML = globalThis.FoldArt.draw(page.art);
        intro.append(vignette);
      }
      holder.replaceChildren(top, intro);
      if (page.body.trim()) holder.append(body);
      if (!ending) holder.append(choices);
      holder.append(footer);
      showPage(current - 1);
      if (focusTitle) heading.focus();
    }

    function syncBook() {
      const book = getBook();
      if (book !== sessionBook) {
        discovered.clear();
        sessionBook = book;
      }
      return book;
    }

    function start() {
      syncBook();
      path = [1];
      render();
    }

    function resume() {
      const { pages } = syncBook();
      const valid = path.every((page, i) => i === 0 ||
        pages[path[i - 1] - 1].choices.some(choice => choice.to === page));
      if (!valid) path = [1];
      render();
    }

    return { start, resume };
  }

  globalThis.StoryReader = Object.freeze({ mount });
})();
