(function () {
  const dock = document.getElementById('displayOptions');
  if (!dock) return;

  const ids = ['granularity','referenceStyle','referencePosition','showRedLetters','suppressParagraphs','highlightMatches','showReferenceLinks','showDefinitions','showStrongs','preserveNotes','showInlineVerseNumbers'];
  const controls = Object.fromEntries(ids.map((id) => [id, document.getElementById(id)]));

  function readSavedSettings() {
    const prefix = 'bibleDisplaySettings=';
    const cookie = document.cookie.split(';').map((value) => value.trim()).find((value) => value.startsWith(prefix));
    if (!cookie) return {};
    try { return JSON.parse(decodeURIComponent(cookie.slice(prefix.length))) || {}; }
    catch (error) { return {}; }
  }

  function saveSettings() {
    const settings = {
      granularity: controls.granularity?.value || 'Verse',
      reference_style: controls.referenceStyle?.value || 'Wikilink',
      reference_position: controls.referencePosition?.value || 'Ref First',
      showRedLetters: Boolean(controls.showRedLetters?.checked),
      suppressParagraphs: Boolean(controls.suppressParagraphs?.checked),
      highlight: Boolean(controls.highlightMatches?.checked),
      showReferenceLinks: Boolean(controls.showReferenceLinks?.checked),
      showDefinitions: Boolean(controls.showDefinitions?.checked),
      showStrongs: Boolean(controls.showStrongs?.checked),
      preserveNotes: Boolean(controls.preserveNotes?.checked),
      newLineVerse: Boolean(controls.showInlineVerseNumbers?.checked)
    };
    const secure = window.location.protocol === 'https:' ? '; Secure' : '';
    document.cookie = `bibleDisplaySettings=${encodeURIComponent(JSON.stringify(settings))}; Path=/; Max-Age=31536000; SameSite=Lax${secure}`;
    const params = new URLSearchParams(window.location.search);
    Object.entries(settings).forEach(([key, value]) => {
      const paramKey = key === 'reference_style' ? 'reference_style' : key === 'reference_position' ? 'reference_position' : key;
      if (value && value !== 'Verse' && value !== 'Wikilink' && value !== 'Ref First') {
        params.set(paramKey, value);
      } else {
        params.delete(paramKey);
      }
    });
    const newUrl = `${window.location.pathname}?${params.toString()}`;
    window.history.replaceState({}, '', newUrl);
  }

  function syncButton(button) {
    const control = document.getElementById(button.dataset.optionControl || '');
    if (!control) return;
    let active = false;
    let label = button.dataset.optionLabel || '';
    if (control instanceof HTMLInputElement && control.type === 'checkbox') {
      active = control.checked;
      if (control.id === 'showRedLetters') label = 'Red Letter';
      if (control.id === 'suppressParagraphs') label = '¶';
      if (control.id === 'highlightMatches') label = 'Highlight Search';
      if (control.id === 'showReferenceLinks') label = 'Links';
      if (control.id === 'showDefinitions') label = 'Definitions';
      if (control.id === 'showStrongs') label = 'Strong’s';
      if (control.id === 'preserveNotes') label = 'Preserve notes';
      if (control.id === 'showInlineVerseNumbers') label = 'Newline Verse';
    } else if (control instanceof HTMLSelectElement) {
      active = true;
      if (control.id === 'referenceStyle') label = control.value;
      else if (control.id === 'referencePosition') label = control.value === 'Ref First' ? 'Ref First' : 'Ref Last';
      else if (control.id === 'granularity') label = control.value;
    }
    button.textContent = label;
    button.setAttribute('aria-pressed', String(active));
  }

  function syncAllButtons() {
    dock.querySelectorAll('.display-option-button').forEach(syncButton);
  }

  function getSettings() {
    const params = new URLSearchParams(window.location.search);
    const saved = readSavedSettings();
    return {
      granularity: controls.granularity?.value || params.get('granularity') || saved.granularity || 'Verse',
      referenceStyle: controls.referenceStyle?.value || params.get('reference_style') || saved.reference_style || 'Wikilink',
      referencePosition: controls.referencePosition?.value || params.get('reference_position') || saved.reference_position || 'Ref First',
      showRedLetters: controls.showRedLetters ? controls.showRedLetters.checked : saved.showRedLetters !== false,
      suppressParagraphs: controls.suppressParagraphs ? controls.suppressParagraphs.checked : saved.suppressParagraphs !== false,
      highlight: controls.highlightMatches ? controls.highlightMatches.checked : saved.highlight !== false,
      showReferenceLinks: controls.showReferenceLinks ? controls.showReferenceLinks.checked : Boolean(saved.showReferenceLinks),
      showDefinitions: controls.showDefinitions ? controls.showDefinitions.checked : saved.showDefinitions !== false,
      showStrongs: controls.showStrongs ? controls.showStrongs.checked : Boolean(saved.showStrongs),
      preserveNotes: controls.preserveNotes ? controls.preserveNotes.checked : Boolean(saved.preserveNotes),
      newLineVerse: controls.showInlineVerseNumbers ? controls.showInlineVerseNumbers.checked : Boolean(saved.newLineVerse)
    };
  }

  const saved = readSavedSettings();
  if (controls.granularity && saved.granularity) controls.granularity.value = saved.granularity;
  if (controls.referenceStyle && saved.reference_style) controls.referenceStyle.value = saved.reference_style;
  if (controls.referencePosition && saved.reference_position) controls.referencePosition.value = saved.reference_position;
  ['showRedLetters','suppressParagraphs','highlightMatches','showReferenceLinks','showDefinitions','showStrongs','preserveNotes','showInlineVerseNumbers'].forEach((id) => {
    const control = controls[id];
    if (!control) return;
    const savedKey = id === 'highlightMatches' ? 'highlight' : id === 'showInlineVerseNumbers' ? 'newLineVerse' : id;
    if (typeof saved[savedKey] === 'boolean') control.checked = saved[savedKey];
  });

  const params = new URLSearchParams(window.location.search);
  if (params.has('granularity')) controls.granularity && (controls.granularity.value = params.get('granularity'));
  if (params.has('reference_style')) controls.referenceStyle && (controls.referenceStyle.value = params.get('reference_style'));
  if (params.has('reference_position')) controls.referencePosition && (controls.referencePosition.value = params.get('reference_position'));
  ['showRedLetters','showReferenceLinks','showDefinitions','showStrongs','suppressParagraphs','highlightMatches','preserveNotes','newLineVerse'].forEach((key) => {
    const map = {
      showRedLetters: 'showRedLetters', showReferenceLinks: 'showReferenceLinks', showDefinitions: 'showDefinitions',
      showStrongs: 'showStrongs', suppressParagraphs: 'suppressParagraphs', highlightMatches: 'highlight',
      preserveNotes: 'preserveNotes', newLineVerse: 'newLineVerse'
    };
    const paramKey = key === 'newLineVerse' ? 'newLineVerse' : key;
    const controlId = key === 'highlightMatches' ? 'highlightMatches' : key;
    const control = controls[controlId];
    if (control && params.has(paramKey)) {
      const value = params.get(paramKey);
      control.checked = value === '1' || value === 'true';
    }
  });

  dock.querySelectorAll('.display-option-button').forEach((button) => {
    button.addEventListener('click', () => {
      const control = document.getElementById(button.dataset.optionControl || '');
      if (!control) return;
      if (control instanceof HTMLInputElement && control.type === 'checkbox') control.checked = !control.checked;
      else if (control instanceof HTMLSelectElement) control.selectedIndex = (control.selectedIndex + 1) % control.options.length;
      control.dispatchEvent(new Event('change', { bubbles: true }));
    });
  });

  ids.forEach((id) => {
    const control = controls[id];
    if (!control) return;
    control.addEventListener('change', () => {
      saveSettings();
      syncAllButtons();
      window.dispatchEvent(new CustomEvent('bible-display-change', { detail: getSettings() }));
    });
  });

  const toggle = document.getElementById('displayOptionsToggle');
  function setExpanded(expanded) {
    dock.classList.toggle('collapsed', !expanded);
    toggle?.setAttribute('aria-expanded', String(expanded));
  }
  toggle?.addEventListener('click', () => setExpanded(toggle.getAttribute('aria-expanded') !== 'true'));
  setExpanded(window.matchMedia('(max-width: 640px)').matches ? false : true);

  function reserveDisplayDockSpace() {
    const height = Math.ceil(dock.getBoundingClientRect().height);
    document.documentElement.style.setProperty('--display-options-height', `${height}px`);
    const shell = dock.parentElement?.querySelector('.app-shell') || document.querySelector('.app-shell');
    if (shell) {
      shell.style.paddingBottom = `${height + 32}px`;
    }
  }

  reserveDisplayDockSpace();
  window.addEventListener('resize', reserveDisplayDockSpace);
  const dockObserver = typeof ResizeObserver === 'function' ? new ResizeObserver(reserveDisplayDockSpace) : null;
  dockObserver?.observe(dock);

  const WORD_RE = /[\p{L}\p{M}]+(?:['’][\p{L}\p{M}]+)*/gu;

  function appendRenderedText(parent, text, settings, highlightTerms) {
    if (!text) return;
    const terms = new Set((highlightTerms || []).map((term) => String(term).toLocaleLowerCase()));
    let cursor = 0;
    for (const match of text.matchAll(WORD_RE)) {
      if (match.index > cursor) parent.append(document.createTextNode(text.slice(cursor, match.index)));
      const word = match[0];
      let wordNode;
      if (settings.showDefinitions) {
        wordNode = document.createElement('button');
        wordNode.type = 'button';
        wordNode.className = 'dictionary-word';
        wordNode.dataset.dictionaryWord = word;
        wordNode.setAttribute('aria-haspopup', 'dialog');
        wordNode.setAttribute('aria-expanded', 'false');
        wordNode.textContent = word;
      } else {
        wordNode = document.createTextNode(word);
      }
      if (terms.has(word.toLocaleLowerCase()) && settings.highlight) {
        const highlighted = document.createElement('mark');
        highlighted.className = 'highlight-match';
        highlighted.append(wordNode);
        parent.append(highlighted);
      } else {
        parent.append(wordNode);
      }
      cursor = match.index + word.length;
    }
    if (cursor < text.length) parent.append(document.createTextNode(text.slice(cursor)));
  }

  function renderVerseText(parent, rawText, settings) {
    parent.replaceChildren();
    let buffer = '';
    let red = false;
    let bracketed = false;

    const flush = () => {
      if (!buffer) return;
      const span = document.createElement('span');
      if (red && settings.showRedLetters) span.classList.add('red-letter');
      if (bracketed) span.classList.add('bracketed-phrase');
      appendRenderedText(span, buffer, settings);
      parent.append(span);
      buffer = '';
    };

    let source = String(rawText || parent.dataset.rawText || parent.textContent || '');
    source = source.replaceAll('â¹', '‹').replaceAll('âº', '›').replaceAll('Â¶', '¶');
    for (let index = 0; index < source.length;) {
      if (source.startsWith('‹', index)) { flush(); red = true; index++; continue; }
      if (source.startsWith('›', index)) { flush(); red = false; index++; continue; }
      if (source.startsWith('[', index)) { flush(); bracketed = true; index++; continue; }
      if (source.startsWith(']', index)) { flush(); bracketed = false; index++; continue; }
      if (source.startsWith('¶', index)) { flush(); if (!settings.suppressParagraphs) parent.append(document.createTextNode('¶')); index++; continue; }
      const strongMatch = /^\{([HG]\d+)\}/.exec(source.slice(index));
      if (strongMatch) {
        flush();
        if (settings.showStrongs) {
          const marker = document.createElement('a');
          marker.className = 'strongs-marker';
          marker.href = `/strongs/${encodeURIComponent(strongMatch[1])}`;
          marker.textContent = strongMatch[1];
          marker.title = `Strong’s ${strongMatch[1]}`;
          parent.append(marker);
        }
        index += strongMatch[0].length;
        continue;
      }
      buffer += source[index];
      index++;
    }
    flush();
  }

  function formatReference(reference, settings) {
    return settings.referenceStyle === 'Wikilink' ? `[[${reference}]]` : reference;
  }

  function rerenderVerseUsages() {
    const settings = getSettings();
    document.querySelectorAll('[data-verse-usage]').forEach((item) => {
      const reference = item.dataset.reference || '';
      const url = item.dataset.url || '';
      let referenceNode = item.querySelector('.verse-reference');
      if (!referenceNode) {
        referenceNode = document.createElement('span');
        referenceNode.className = 'verse-reference';
        item.prepend(referenceNode);
      }
      referenceNode.replaceChildren();

      referenceNode.querySelectorAll('a').forEach((link) => link.remove());
      if (settings.showReferenceLinks && url) {
        const link = document.createElement('a');
        link.href = url;
        link.textContent = formatReference(reference, settings);
        referenceNode.replaceChildren(link);
      } else {
        referenceNode.replaceChildren(document.createTextNode(formatReference(reference, settings)));
      }

      const textNode = item.querySelector('.dictionary-verse-text, .strongs-usage-text');
      const wordNode = item.querySelector('.dictionary-verse-words, .strongs-usage-words');
      const highlightTerms = wordNode
        ? wordNode.textContent.split(',').map((word) => word.trim()).filter(Boolean)
        : [];
      if (textNode) renderVerseText(textNode, textNode.dataset.rawText || textNode.textContent, settings, highlightTerms);

      if (settings.referencePosition === 'Ref Last') {
        item.append(referenceNode);
      } else {
        item.insertBefore(referenceNode, item.firstChild);
      }
    });
  }

  window.addEventListener('bible-display-change', rerenderVerseUsages);
  window.BibleDisplayOptions = { getSettings, syncAllButtons, saveSettings, renderVerseText, rerenderVerseUsages };
  syncAllButtons();
  rerenderVerseUsages();

  const definitionCache = new Map();
  const definitionPopover = document.createElement('aside');
  definitionPopover.className = 'dictionary-popover shared-definition-popover';
  definitionPopover.hidden = true;
  definitionPopover.setAttribute('role', 'dialog');
  definitionPopover.setAttribute('aria-live', 'polite');
  definitionPopover.innerHTML = '<div class="dictionary-popover-header"><div><h2></h2><p class="dictionary-popover-resolution"></p></div><button type="button" class="secondary" aria-label="Close definition">×</button></div><div class="dictionary-popover-content"></div><a class="dictionary-popover-link">Open dictionary entry</a>';
  document.body.append(definitionPopover);
  const popoverTitle = definitionPopover.querySelector('h2');
  const popoverResolution = definitionPopover.querySelector('.dictionary-popover-resolution');
  const popoverContent = definitionPopover.querySelector('.dictionary-popover-content');
  const popoverClose = definitionPopover.querySelector('button');
  const popoverLink = definitionPopover.querySelector('.dictionary-popover-link');
  let activeWordButton = null;
  let popoverTimer = 0;
  let popoverRequest = 0;
  let popoverPinned = false;

  function positionDefinitionPopover(button) {
    const rect = button.getBoundingClientRect();
    const width = Math.min(390, window.innerWidth - 20);
    const left = Math.max(10, Math.min(rect.left, window.innerWidth - width - 10));
    const top = rect.bottom + 8 + 340 < window.innerHeight ? rect.bottom + 8 : Math.max(10, rect.top - 348);
    definitionPopover.style.left = `${left}px`;
    definitionPopover.style.top = `${top}px`;
  }

  async function showDefinition(button, pin = false) {
    if (!getSettings().showDefinitions || !button?.dataset.dictionaryWord) return;
    if (popoverPinned && !pin) return;
    clearTimeout(popoverTimer);
    activeWordButton?.setAttribute('aria-expanded', 'false');
    activeWordButton = button;
    popoverPinned = pin;
    button.setAttribute('aria-expanded', 'true');
    definitionPopover.hidden = false;
    definitionPopover.classList.toggle('is-pinned', pin);
    popoverTitle.textContent = button.dataset.dictionaryWord;
    popoverResolution.textContent = '';
    popoverContent.textContent = 'Looking up definition…';
    popoverLink.hidden = true;
    positionDefinitionPopover(button);

    const requestId = ++popoverRequest;
    const word = button.dataset.dictionaryWord;
    try {
      let lookup = definitionCache.get(word.toLocaleLowerCase());
      if (!definitionCache.has(word.toLocaleLowerCase())) {
        const response = await fetch(`/api/dictionary/lookup?${new URLSearchParams({ word })}`);
        const data = await response.json();
        if (!response.ok && response.status !== 404) throw new Error(data.detail || 'The dictionary lookup failed.');
        lookup = response.ok ? data : null;
        definitionCache.set(word.toLocaleLowerCase(), lookup);
      }
      if (requestId !== popoverRequest || activeWordButton !== button) return;
      popoverContent.replaceChildren();
      if (!lookup) {
        popoverContent.textContent = 'No dictionary entry was found for this word.';
        return;
      }
      popoverTitle.textContent = lookup.headword.charAt(0).toLocaleUpperCase() + lookup.headword.slice(1);
      if (lookup.is_lemma) popoverResolution.textContent = `${word} is a form of ${lookup.headword}.`;
      const definitions = lookup.definitions.filter((entry) => !entry.is_headword_preface).slice(0, 3);
      const list = document.createElement('ol');
      definitions.forEach((entry) => {
        const item = document.createElement('li');
        if (entry.part_of_speech) {
          const part = document.createElement('em');
          part.textContent = `${entry.part_of_speech}. `;
          item.append(part);
        }
        item.append(document.createTextNode(entry.definition || ''));
        list.append(item);
      });
      if (definitions.length) popoverContent.append(list);
      else popoverContent.textContent = 'No definition text is available.';
      popoverLink.href = `/dictionary?q=${encodeURIComponent(lookup.headword)}`;
      popoverLink.hidden = false;
      positionDefinitionPopover(button);
    } catch (error) {
      if (requestId === popoverRequest) popoverContent.textContent = error.message || 'The dictionary lookup failed.';
    }
  }

  function closeDefinitionPopover() {
    clearTimeout(popoverTimer);
    popoverRequest++;
    activeWordButton?.setAttribute('aria-expanded', 'false');
    activeWordButton = null;
    popoverPinned = false;
    definitionPopover.hidden = true;
    definitionPopover.classList.remove('is-pinned');
  }

  document.addEventListener('pointerover', (event) => {
    const button = event.target.closest('.dictionary-word');
    if (button && !button.contains(event.relatedTarget) && !popoverPinned) {
      clearTimeout(popoverTimer);
      popoverTimer = setTimeout(() => showDefinition(button), 450);
    }
  });
  document.addEventListener('pointerout', (event) => {
    if (event.target.closest('.dictionary-word') && !definitionPopover.contains(event.relatedTarget)) {
      clearTimeout(popoverTimer);
      if (!popoverPinned) popoverTimer = setTimeout(closeDefinitionPopover, 250);
    }
  });
  document.addEventListener('focusin', (event) => {
    const button = event.target.closest('.dictionary-word');
    if (button) showDefinition(button);
  });
  document.addEventListener('click', (event) => {
    const button = event.target.closest('.dictionary-word');
    if (button) {
      event.preventDefault();
      if (activeWordButton === button && popoverPinned) closeDefinitionPopover();
      else showDefinition(button, true);
    } else if (event.target.closest('.display-option-button[data-option-control="showDefinitions"]') && !getSettings().showDefinitions) {
      closeDefinitionPopover();
    } else if (popoverPinned && !definitionPopover.contains(event.target)) {
      closeDefinitionPopover();
    }
  });
  definitionPopover.addEventListener('pointerover', () => clearTimeout(popoverTimer));
  definitionPopover.addEventListener('pointerout', (event) => {
    if (!definitionPopover.contains(event.relatedTarget) && !popoverPinned) popoverTimer = setTimeout(closeDefinitionPopover, 250);
  });
  popoverClose.addEventListener('click', closeDefinitionPopover);
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !definitionPopover.hidden) closeDefinitionPopover();
  });
})();
