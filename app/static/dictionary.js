document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('dictionarySearchForm');
  const input = document.getElementById('dictionarySearchInput');
  const searchButton = document.getElementById('dictionarySearchButton');
  const status = document.getElementById('dictionaryStatus');
  const results = document.getElementById('dictionaryResults');
  const loadMoreButton = document.getElementById('dictionaryLoadMore');
  const themeToggle = document.getElementById('themeToggle');
  const pageSize = 50;
  let currentQuery = '';
  let currentOffset = 0;
  let currentTotal = 0;
  let latestRequest = 0;

  function appendText(parent, tagName, className, text) {
    const element = document.createElement(tagName);
    if (className) element.className = className;
    element.textContent = text;
    parent.append(element);
    return element;
  }

  function renderEntry(word) {
    const article = document.createElement('article');
    article.className = 'dictionary-entry';
    appendText(
      article,
      'h3',
      'dictionary-headword',
      word.headword.charAt(0).toLocaleUpperCase() + word.headword.slice(1)
    );

    const definitions = word.definitions;
    const first = definitions[0];
    const hasHeadwordPreface = Boolean(first?.is_headword_preface);
    if (first?.part_of_speech) {
      const heading = document.createElement('p');
      heading.className = 'dictionary-entry-heading';
      const headword = document.createElement('strong');
      headword.textContent = word.headword.toLocaleUpperCase();
      heading.append(headword, ', ');
      const partOfSpeech = document.createElement('em');
      partOfSpeech.textContent = first.part_of_speech;
      heading.append(partOfSpeech);

      if (hasHeadwordPreface && first.definition) {
        heading.append(document.createTextNode(` ${first.definition}`));
      }
      if (first.etymology) {
        heading.append(document.createTextNode(` ${first.etymology}`));
      }
      article.append(heading);
      if (hasHeadwordPreface && first.notes.length) {
        appendText(article, 'p', 'dictionary-meta', first.notes.join(' '));
      }
      if (hasHeadwordPreface && first.languages.length) {
        appendText(article, 'p', 'dictionary-meta', `Languages: ${first.languages.join(', ')}`);
      }
    }

    const numberedDefinitions = hasHeadwordPreface
      ? definitions.slice(1)
      : definitions;
    const definitionList = document.createElement('ol');
    definitionList.className = 'dictionary-definition-list';
    numberedDefinitions.forEach((entry, index) => {
      const item = document.createElement('li');
      item.className = 'dictionary-definition-item';
      appendText(item, 'p', 'dictionary-definition', entry.definition || '');

      if (entry.etymology && !(index === 0 && entry === first)) {
        appendText(item, 'p', 'dictionary-etymology', entry.etymology);
      }
      if (entry.notes.length) {
        appendText(item, 'p', 'dictionary-meta', entry.notes.join(' '));
      }
      if (entry.languages.length) {
        appendText(item, 'p', 'dictionary-meta', `Languages: ${entry.languages.join(', ')}`);
      }
      definitionList.append(item);
    });
    if (numberedDefinitions.length) {
      definitionList.start = 1;
      article.append(definitionList);
    }

    void appendStrongNumbers(article, word.headword);
    results.append(article);
  }

  async function search(query, append = false) {
    if (!query.trim()) {
      status.textContent = 'Enter a word to search.';
      return;
    }

    const requestId = ++latestRequest;
    if (!append) {
      currentQuery = query.trim();
      currentOffset = 0;
      results.replaceChildren();
    }
    status.textContent = 'Searching…';
    searchButton.disabled = true;
    loadMoreButton.disabled = true;

    try {
      const params = new URLSearchParams({
        q: currentQuery,
        limit: String(pageSize),
        offset: String(currentOffset)
      });
      const response = await fetch(`/api/dictionary/search?${params}`);
      const data = await response.json();
      if (requestId !== latestRequest) return;
      if (!response.ok) {
        throw new Error(data.detail || 'The dictionary search failed.');
      }

      data.results.forEach(renderEntry);
      currentOffset += data.results.length;
      currentTotal = data.total;
      status.textContent = data.total
        ? `Showing ${currentOffset} of ${data.total} words (${data.definition_count} definitions loaded) for "${data.query}".`
        : `No definitions found for "${data.query}".`;
      loadMoreButton.hidden = currentOffset >= currentTotal;
      history.replaceState(null, '', `?q=${encodeURIComponent(currentQuery)}`);
    } catch (error) {
      if (requestId !== latestRequest) return;
      status.textContent = error.message || 'The dictionary search failed.';
      loadMoreButton.hidden = true;
    } finally {
      if (requestId === latestRequest) {
        searchButton.disabled = false;
        loadMoreButton.disabled = false;
      }
    }
  }

  function appendStrongNumbers(article, headword) {
    const section = document.createElement('section');
    section.className = 'dictionary-strongs-section';
    const status = appendText(section, 'p', 'dictionary-strongs-loading', 'Loading Strong’s details…');
    article.append(section);

    let loaded = false;
    let verseOffset = 0;
    let verseCount = 0;
    let isLoading = false;

    const fetchDetails = async (appendVerses = false) => {
      if (isLoading) return;
      if (!appendVerses && loaded) return;
      isLoading = true;

      try {
        const response = await fetch('/api/dictionary/strongs', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ words: [headword], limit: 50, offset: verseOffset })
        });
        const data = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(data.detail || 'Strong’s details unavailable.');

        const detail = data?.[headword.casefold?.() ?? String(headword).toLocaleLowerCase()];
        if (!detail) {
          section.remove();
          return;
        }

        if (!appendVerses) {
          loaded = true;
          status.remove();

          if (detail.strongs.length) {
            appendText(section, 'h4', '', 'Strong’s numbers translating this word');
            const list = document.createElement('ul');
            detail.strongs.forEach((entry) => {
              const item = document.createElement('li');
              const link = document.createElement('a');
              link.href = `/strongs/${encodeURIComponent(entry.number)}`;
              link.textContent = entry.number;
              item.append(link);

              if (entry.xlit) appendText(item, 'span', 'dictionary-strongs-translit', entry.xlit);
              appendText(item, 'span', 'dictionary-strongs-count', `${entry.count} occurrence${entry.count === 1 ? '' : 's'}`);
              list.append(item);
            });
            section.append(list);
          }

          if (detail.verse_count) {
            appendText(section, 'h4', 'dictionary-verse-heading', 'Verses containing this word and its forms');
            if (detail.forms.length) {
              appendText(section, 'p', 'dictionary-strongs-forms', `Forms: ${detail.forms.join(', ')}`);
            }

            const verseList = document.createElement('ol');
            verseList.className = 'dictionary-verse-list';
            section.append(verseList);

            section._verseList = verseList;
            verseCount = detail.verse_count;
          }
        }

        if (detail.verses) {
          detail.verses.forEach((usage) => {
            const item = document.createElement('li');
            item.dataset.verseUsage = 'true';
            item.dataset.reference = usage.reference;
            item.dataset.url = usage.url;

            if (usage.words.length) {
              appendText(item, 'span', 'dictionary-verse-words', usage.words.join(', '));
            }
            const textNode = appendText(item, 'p', 'dictionary-verse-text', usage.text);
            textNode.dataset.rawText = usage.raw_text || usage.text;
            section._verseList.append(item);
          });
          if (window.BibleDisplayOptions) window.BibleDisplayOptions.rerenderVerseUsages();
          verseOffset += detail.verses.length;
          if (verseOffset < verseCount) {
            setTimeout(() => fetchDetails(true), 50);
          }
        }
      } catch (error) {
        status.hidden = false;
        status.textContent = error.message || 'Strong’s details unavailable.';
      } finally {
        isLoading = false;
      }
    };

    if ('IntersectionObserver' in window) {
      const observer = new IntersectionObserver((entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          observer.disconnect();
          fetchDetails();
        }
      }, { rootMargin: '200px 0px' });
      observer.observe(section);
    } else {
      fetchDetails();
    }
  }

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    search(input.value);
  });
  loadMoreButton.addEventListener('click', () => search(currentQuery, true));

  const isDark = document.body.classList.contains('dark');
  themeToggle.textContent = isDark ? 'Light mode' : 'Dark mode';
  themeToggle.setAttribute('aria-pressed', String(isDark));
  themeToggle.addEventListener('click', () => {
    const nextTheme = document.body.classList.contains('dark') ? 'light' : 'dark';
    document.body.classList.toggle('dark', nextTheme === 'dark');
    localStorage.setItem('bibleapp-theme', nextTheme);
    themeToggle.textContent = nextTheme === 'dark' ? 'Light mode' : 'Dark mode';
    themeToggle.setAttribute('aria-pressed', String(nextTheme === 'dark'));
  });

  if (input.value.trim()) {
    search(input.value);
  }
});
