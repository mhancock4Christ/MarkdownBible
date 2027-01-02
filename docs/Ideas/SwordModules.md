Build a Windows-compatible Python tool that converts an installed CrossWire SWORD dictionary module, starting with Hitchcock, into a SQLite database for use by my app.

Requirements:
- Use the official SWORD library/API to enumerate dictionary keys and retrieve entries. Do not parse SWORD module files directly.
- Before writing code, inspect the available SWORD Python bindings and their actual API. Do not invent method names. If Python bindings are unavailable or impractical on Windows, propose and implement a small, reliable alternative using an official SWORD command-line utility or a minimal C++ helper called from Python.
- Preserve each entry’s raw markup exactly as returned by SWORD. Do not strip tags, convert markup, or assume entries are well-formed XML.
- Store module metadata, including module name, description, encoding, and markup type when available.
- Use this SQLite schema unless the API requires a justified adjustment:

  CREATE TABLE module_info (
      module_name TEXT PRIMARY KEY,
      description TEXT,
      markup_type TEXT,
      encoding TEXT
  );

  CREATE TABLE entries (
      id INTEGER PRIMARY KEY,
      module_name TEXT NOT NULL,
      entry_key TEXT NOT NULL,
      entry_order INTEGER NOT NULL,
      raw_markup TEXT NOT NULL,
      FOREIGN KEY (module_name) REFERENCES module_info(module_name)
  );

  CREATE INDEX entries_lookup ON entries(module_name, entry_key);

- Support Windows paths and UTF-8 correctly. Use parameterized SQL, transactions, and clear error messages.
- Include a command-line interface with arguments for the module name, SWORD data directory, and output `.db` path.
- Include a small example showing how my app can look up an entry by key.
- Include setup instructions specifically for Windows, and distinguish verified installation steps from anything that depends on the user’s SWORD installation.
- Add validation that reports the number of entries imported and checks several sample records without changing their markup.
- Explain any limitations, especially whether linked entries or non-text content are retained.

First, give me a short implementation plan and identify which SWORD API or utility you verified. Then provide the complete code and Windows setup/run instructions.