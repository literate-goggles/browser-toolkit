function enableChatGPTFullscreen(document) {
  const turnSelector =
    '[data-talvt-turn-state], [data-turn="assistant"], [data-testid^="conversation-turn-"], article';
  const finalSelector = '[data-turn-response="answer"], [data-final-response]';
  const legacySelector =
    '[data-response-body], [data-message-author-role="assistant"]';
  const copySelector =
    'button[data-testid="copy-turn-action-button"], button[aria-label="Copy response"]';
  const buttonClass = "lg-chatgpt-fullscreen";
  let reader = null;
  let cancelPending = null;

  function iconButton(label, pathData) {
    const button = document.createElement("button");
    button.type = "button";
    button.title = label;
    button.setAttribute("aria-label", label);

    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 20 20");
    svg.setAttribute("width", "20");
    svg.setAttribute("height", "20");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS(svg.namespaceURI, "path");
    path.setAttribute("d", pathData);
    path.setAttribute("fill", "none");
    path.setAttribute("stroke", "currentColor");
    path.setAttribute("stroke-width", "1.5");
    path.setAttribute("stroke-linecap", "round");
    path.setAttribute("stroke-linejoin", "round");
    svg.append(path);
    button.append(svg);
    return button;
  }

  async function openReader(answer, trigger, restoreScroll) {
    if (!answer || reader || document.fullscreenElement) return;

    // Keep the virtualized turn at its original height while the answer is
    // in the top layer. Leave the live math, code editors and links in place.
    const spacer = document.createElement("div");
    spacer.className = "lg-chatgpt-spacer";
    spacer.style.height = `${answer.getBoundingClientRect().height}px`;
    answer.after(spacer);

    const exit = iconButton(
      "Exit fullscreen (Esc)",
      "M3 7h4V3m6 0v4h4M3 13h4v4m6 0v-4h4"
    );
    exit.className = "lg-chatgpt-exit";
    const previousTabIndex = answer.getAttribute("tabindex");
    answer.tabIndex = -1;
    answer.classList.add("lg-chatgpt-reader");
    answer.style.setProperty(
      "--lg-reader-background",
      document.defaultView.getComputedStyle(document.body).backgroundColor
    );
    answer.append(exit);

    let inPage = false;

    function cleanup() {
      document.removeEventListener("fullscreenchange", onFullscreenChange);
      document.removeEventListener("keydown", onKeyDown, true);
      if (inPage) answer.removeAttribute("popover");
      exit.remove();
      spacer.remove();
      answer.classList.remove("lg-chatgpt-reader");
      answer.style.removeProperty("--lg-reader-background");
      if (previousTabIndex === null) answer.removeAttribute("tabindex");
      else answer.setAttribute("tabindex", previousTabIndex);
      reader = null;
      restoreScroll?.();
      trigger?.focus({ preventScroll: true });
    }

    function onFullscreenChange() {
      if (document.fullscreenElement !== answer) cleanup();
    }

    function onKeyDown(event) {
      if (event.key === "Escape") {
        event.stopPropagation();
        close();
      }
    }

    function close() {
      if (document.fullscreenElement === answer) {
        document.exitFullscreen().catch(onFullscreenChange);
      } else {
        cleanup();
      }
    }

    reader = { answer, close };
    exit.addEventListener("click", close);
    try {
      await answer.requestFullscreen({ navigationUI: "hide" });
      if (reader?.close !== close) {
        // The feature was switched off during the fullscreen transition.
        if (document.fullscreenElement === answer)
          await document.exitFullscreen();
        return;
      }
      document.addEventListener("fullscreenchange", onFullscreenChange);
    } catch {
      // A top-layer popover still isolates the answer if Chrome denies
      // fullscreen. A fixed element would be clipped by the chat scroller.
      if (reader?.close !== close) return;
      if (
        !answer.isConnected ||
        !answer.showPopover ||
        answer.hasAttribute("popover")
      ) {
        cleanup();
        return;
      }
      inPage = true;
      answer.popover = "manual";
      answer.showPopover();
    }
    document.addEventListener("keydown", onKeyDown, true);
    answer.scrollTop = 0;
    answer.focus({ preventScroll: true });
  }

  function getAnswer(turn) {
    return (
      turn.querySelector(finalSelector) || turn.querySelector(legacySelector)
    );
  }

  function latestAnswer(root) {
    // The toolbar may not be mounted yet. Skip hidden conversation branches.
    const turns = root.querySelectorAll(turnSelector);
    for (let i = turns.length - 1; i >= 0; i--) {
      const turn = turns[i];
      if (turn.matches('[data-turn="user"]')) continue;
      const answer = getAnswer(turn);
      if (
        answer &&
        !answer.closest(
          '[hidden], [inert], [aria-hidden="true"], [data-transcript-hidden="true"]'
        ) &&
        answer.getClientRects().length
      ) {
        return answer;
      }
    }
    return null;
  }

  function hasUnloadedTail(thread) {
    // The virtual list reserves the full conversation height. Its inner
    // stack contains just the turns currently rendered by ChatGPT.
    const turns = thread.querySelectorAll("[data-virtualized-turn]");
    const last = turns[turns.length - 1];
    const list = last?.parentElement?.parentElement;
    return (
      list?.style.height &&
      list.getBoundingClientRect().bottom -
        last.getBoundingClientRect().bottom >
        2
    );
  }

  async function openLatestAnswer(event) {
    if (event.key === "Escape" && cancelPending) {
      cancelPending();
      return;
    }
    if (
      !event.ctrlKey ||
      !event.shiftKey ||
      event.altKey ||
      event.metaKey ||
      event.code !== "KeyF" ||
      event.repeat ||
      event.isComposing ||
      event.defaultPrevented ||
      reader ||
      cancelPending ||
      document.fullscreenElement
    ) {
      return;
    }

    const thread = document.querySelector(
      '.thread-scroll-container:not([data-transcript-hidden="true"]) [data-thread-find-target="conversation"]'
    );
    const scroller = thread?.closest(".thread-scroll-container");
    const needsMount = scroller && hasUnloadedTail(thread);
    let answer = needsMount ? null : latestAnswer(thread || document);
    if (!needsMount && !answer) return;
    event.preventDefault();
    event.stopPropagation();

    const trigger = document.activeElement;
    let restoreScroll;
    if (needsMount) {
      const top = scroller.scrollTop;
      restoreScroll = () => scroller.scrollTo({ top, behavior: "instant" });
      const cancel = () => {
        cancelPending = null;
        restoreScroll();
      };
      cancelPending = cancel;
      scroller.scrollTo({ top: scroller.scrollHeight, behavior: "instant" });
      const deadline = performance.now() + 1500;
      do {
        await new Promise(requestAnimationFrame);
        if (cancelPending !== cancel) return;
        if (!thread.isConnected || document.fullscreenElement || reader) {
          cancel();
          return;
        }
        if (!hasUnloadedTail(thread)) answer = latestAnswer(thread);
      } while (!answer && performance.now() < deadline);
      cancelPending = null;
      if (!answer) return restoreScroll();
    }
    openReader(answer, trigger, restoreScroll);
  }

  function addButton(turn) {
    if (!getAnswer(turn)) return;

    // Current ChatGPT groups the prompt and reply in one turn. The prompt
    // has its own nested toolbar. Only the reply toolbar is a direct child.
    const copy = turn.matches("[data-talvt-turn-state]")
      ? turn.querySelector(":scope > .turn-action-controls button")
      : turn.querySelector(copySelector);
    if (!copy || copy.parentElement.querySelector(`.${buttonClass}`)) return;

    const button = iconButton(
      "Read response in fullscreen",
      "M3 7V4a1 1 0 0 1 1-1h3m6 0h3a1 1 0 0 1 1 1v3M3 13v3a1 1 0 0 0 1 1h3m6 0h3a1 1 0 0 0 1-1v-3"
    );
    button.className = copy.className;
    button.classList.add(buttonClass);
    button.title = "Read response in fullscreen (Ctrl+Shift+F for latest)";
    button.addEventListener("click", () => openReader(getAnswer(turn), button));
    copy.after(button);
  }

  // Turns can be mounted, replaced or completed without a page load. Only
  // revisit a turn when its response or action buttons are added.
  const relevant = `${finalSelector}, ${legacySelector}, ${copySelector}, .turn-action-controls button`;
  const observer = new MutationObserver((records) => {
    if (reader && !reader.answer.isConnected) reader.close();
    const turns = new Set();
    for (const { addedNodes } of records) {
      for (const node of addedNodes) {
        if (
          node.nodeType !== Node.ELEMENT_NODE ||
          node.classList.contains(buttonClass)
        )
          continue;
        if (node.matches(relevant)) turns.add(node.closest(turnSelector));
        for (const child of node.querySelectorAll(relevant)) {
          turns.add(child.closest(turnSelector));
        }
      }
    }
    turns.delete(null);
    turns.forEach(addButton);
  });
  document.querySelectorAll(turnSelector).forEach(addButton);
  document.addEventListener("keydown", openLatestAnswer, true);
  observer.observe(document.body, { childList: true, subtree: true });

  return () => {
    document.removeEventListener("keydown", openLatestAnswer, true);
    observer.disconnect();
    cancelPending?.();
    reader?.close();
    document
      .querySelectorAll(`.${buttonClass}`)
      .forEach((button) => button.remove());
  };
}
