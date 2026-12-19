# Flightfolio

Flightfolio is a local Windows desktop loyalty-card organizer. The current release version is `3.4.0`; `VERSION.txt` is the release version source.

## For end users

### Install and start

Run the Flightfolio Windows installer and follow its wizard. It installs per Windows user by default to `%LOCALAPPDATA%\Programs\Flightfolio` and offers Start menu and desktop shortcuts. When another version is detected, the wizard offers to remove it first or install over it; reinstalling the same version repairs its files. The unsigned installer may trigger Windows publisher or reputation warnings.

Launch Flightfolio from a selected shortcut or the installation directory. It opens in a resizable desktop window and remembers its window size and maximized state. Close the window to exit.

### Your account and cards

1. Select **Create account** and provide a username, password, name, email, phone, address, country, postal code and age. Passwords must be at least eight characters long.
2. Select **Add a card**, choose a category and country, select a suggested provider or type its name, and enter the membership number and any expiry date and points. Save it to see it grouped by category on the dashboard.
3. Use **Edit** on a card to update or delete it. Use **Log out** to switch accounts.

A session lasts nine days and is renewed when a valid session is restored on opening the app. Expiry dates are red when less than a year away (including past dates), blue when at least a year away, and green when no date is set.

The country list covers UN member and observer states, with preferred countries shown first. The provider directory is a small, curated starting list, not a complete list of providers or countries of operation. Card details and balances are entered manually. Flightfolio does not connect to loyalty providers, authenticate with them, retrieve balances, or provide their logos. Verify important information with your provider.

### Privacy, backups and uninstalling

Accounts and cards are separated by the application, but the local database and session token are **not encrypted at rest**. Anyone with access to the Windows user's data directory can read them. Passwords are salted and hashed. Use a separate Windows account and disk encryption where privacy is important.

The data is stored in `%LOCALAPPDATA%\Flightfolio`, outside the installation directory. Back up this directory to retain your data. Uninstall through Windows Installed apps or the generated uninstaller; uninstall preserves this directory. Remove it separately if you want to delete local data, after backing up anything you need.

## For developers

### Run from source

On Windows, install a compatible Python and WebView2 runtime, then from the project root create a virtual environment and install the dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

The application loads its local HTML in a pywebview window; opening `static\index.html` directly in a browser does not provide the Python API. The source dependency is `pywebview>=5.4,<7`.

### Project layout and architecture

- `app.py` creates the desktop window and exposes `AppAPI` to JavaScript. It handles authentication, sessions, card CRUD, and window settings in SQLite.
- `countries.py` contains the offline country list and preferred-country ordering.
- `static\` contains the offline HTML, CSS and JavaScript frontend. The frontend calls the Python API through `window.pywebview.api`.
- `tests\test_app.py` exercises backend account isolation, card operations, validation, and session behavior.
- `packaging\` contains the PyInstaller spec, runtime hook, installer configuration, icon generator and build script. `BUILD.md` describes the build and its prerequisites.
- `VERSION.txt`, `LICENSE.txt`, and `EULA.txt` contain the release version and applicable terms.

On Windows, the database is `%LOCALAPPDATA%\Flightfolio\flightfolio.db` and the session token is in the adjacent `session` file. The database stores a hash of the token, salted PBKDF2 password hashes, user records, cards and window settings. Card operations are scoped to the signed-in user; this is application-level isolation, not encryption or protection against someone with filesystem access.

### Test and package

Run the backend tests from the project root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

These tests do not replace desktop UI or installer testing. For a Windows installer, follow `BUILD.md`: it covers PyInstaller, Inno Setup, the complete fixed-version WebView2 runtime, output paths and clean offline-machine verification. The existing installer build has not been verified on a clean offline machine.

For technical changes, update `VERSION.txt`: increment patch for fixes, minor for backward-compatible features, or major for breaking changes, resetting less significant components as appropriate. The packaging script reads this file. Provider integrations would require provider-specific authorization, supported APIs and appropriate agreements.

The initial directory in `app.py` covers selected home markets only. Its sources are the [Air India Maharaja Club FAQ](https://www.airindia.com/in/en/maharaja-club/faqs.html), [Emirates Skywards FAQ](https://www.emirates.com/us/english/help/faq-topics/emirates-skywards), and [Tesco UK Clubcard terms](https://www.tesco.com/groceries/en-GB/zone/clubcard-terms-and-conditions). These entries do not imply that other markets are unsupported by the providers. Provider API access is separate from listing a program; for example, [IAG Loyalty](https://developer.iagloyalty.com/get-started) requires approved partner credentials.

## License

Flightfolio is proprietary. Free personal and non-commercial nonprofit use is permitted under `LICENSE.txt`; commercial use and distribution require prior written permission or approval as described there. See `EULA.txt` for installer terms and the license files for full conditions and third-party rights.