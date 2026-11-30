(() => {
  'use strict';

  function item(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function action(className, text, handler) {
    const node = item('button', className, text);
    node.type = 'button';
    node.addEventListener('click', () => handler?.());
    return node;
  }

  function mount(host, callbacks = {}, listenHost) {
    const docket = item('section', 'case-docket');
    docket.setAttribute('aria-label', '修复委托');
    const intro = item('div', 'case-docket__intro');
    const heading = item('div', 'case-docket__heading');
    const seal = item('i', 'case-docket__seal');
    seal.setAttribute('aria-hidden', 'true');
    const title = item('h2', '', '修复委托');
    const picker = action('case-docket__picker', '', callbacks.onPick);
    picker.title = '选择委托';
    picker.setAttribute('aria-haspopup', 'dialog');
    const task = item('p', 'case-docket__task');
    heading.append(seal, title, picker);
    intro.append(heading, task);

    const controls = item('div', 'case-docket__controls');
    const listen = item('div', 'case-listen');
    listen.setAttribute('role', 'group');
    listen.setAttribute('aria-label', '对照试听');
    const reference = action('case-listen__button case-listen__reference', '听原段', callbacks.onReference);
    const compare = action('case-listen__button case-listen__compare', '听待修段', callbacks.onCompare);
    listen.append(reference, compare);

    const hint = action('case-docket__text-action', '提示', callbacks.onHint);
    hint.title = '查看修复提示';
    const check = action('case-docket__button case-docket__check', '核对纸带', callbacks.onCheck);
    const collect = action('case-docket__button case-docket__collect', '收入曲谱架', callbacks.onCollect);
    const next = action('case-docket__button case-docket__next', '下一份委托', callbacks.onNext);
    const restart = action('case-docket__text-action', '重新修复', callbacks.onRestart);
    if (listenHost) {
      listenHost.classList.add('case-listen-host');
      listenHost.replaceChildren(listen);
    } else {
      docket.classList.add('case-docket--inline-player');
      controls.append(listen);
    }
    controls.append(hint, check, restart, collect, next);

    const feedback = item('p', 'case-docket__feedback');
    feedback.setAttribute('role', 'status');
    feedback.setAttribute('aria-live', 'polite');
    feedback.setAttribute('aria-atomic', 'true');
    docket.append(intro, controls, feedback);
    host.classList.add('case-docket-host');
    host.replaceChildren(docket);

    let index = null;
    let solved = false;
    let playing = null;

    function updateListen() {
      const labels = [
        [reference, 'reference', '听原段', '停止原段'],
        [compare, 'compare', solved ? '听修复段' : '听待修段', solved ? '停止修复段' : '停止待修段']
      ];
      for (const [button, mode, idleLabel, stopLabel] of labels) {
        const active = playing === mode;
        button.textContent = active ? stopLabel : idleLabel;
        button.classList.toggle('case-listen__button--playing', active);
      }
    }

    function setReferencePlaying(mode) {
      playing = mode === true ? 'reference' : mode;
      updateListen();
    }

    function message(text) {
      const value = text || '';
      if (feedback.textContent !== value) feedback.textContent = value;
    }

    function render(state) {
      host.hidden = !state;
      if (listenHost) listenHost.hidden = !state;
      if (!state) {
        index = null;
        solved = false;
        setReferencePlaying(null);
        message('');
        return;
      }
      const previousFocus = document.activeElement;
      const changed = index !== state.index;
      const wasSolved = solved;
      index = state.index;
      solved = Boolean(state.solved);
      if (changed) playing = null;

      docket.classList.toggle('case-docket--solved', solved);
      title.textContent = solved ? '修复完成' : '修复委托';
      picker.textContent = String(index + 1).padStart(2, '0') + ' / ' + String(state.total).padStart(2, '0');
      picker.setAttribute('aria-label', '选择委托，当前第 ' + (index + 1) + ' 份，共 ' + state.total + ' 份');
      task.textContent = solved ? '收入曲谱架后，可以演奏或导出整卷纸带。' : state.task;

      hint.hidden = check.hidden = solved;
      restart.hidden = collect.hidden = next.hidden = !solved;
      next.textContent = index + 1 === state.total ? '查看委托' : '下一份委托';
      updateListen();
      if (state.status !== undefined || changed || solved !== wasSolved) message(state.status);
      if (previousFocus === check && solved) collect.focus({ preventScroll: true });
      if (previousFocus === restart && !solved) reference.focus({ preventScroll: true });
    }

    render(null);
    return { render, message, setReferencePlaying };
  }

  globalThis.ChimeCaseView = { mount };
})();
