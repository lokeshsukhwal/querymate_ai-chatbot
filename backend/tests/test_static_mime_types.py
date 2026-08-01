"""
Regression test for a real bug report: the CRM dashboard's chat popup opened
but stayed completely blank, with no visible error, in the reporting user's
browser. Root cause: `StaticFiles` (which serves the built widget bundle at
/crm/widget-assets/*) relies on the stdlib `mimetypes` module to guess the
Content-Type header from the file extension, and that module's guess
depends on the *host machine's* system mime database. On some systems
(most commonly Windows installs where other software has repointed the
".js" registry association), ".js" resolves to "text/plain" instead of a
JavaScript type. A browser silently refuses to execute a
`<script type="module">` served with a non-JS Content-Type -- no console
error banner, no page-level exception, the popup panel just never gets
anything rendered into it. See app/main.py for the fix (forcing the two
MIME types this app actually serves, regardless of the OS default).
"""
import mimetypes


def test_app_import_forces_js_mime_type():
    # Import triggers the module-level mimetypes.add_type() calls in
    # app/main.py. Importing here (rather than relying on another test
    # module having already done it) makes this test meaningful even if
    # it's the only one that runs.
    import app.main  # noqa: F401

    guessed_type, _ = mimetypes.guess_type("querymate-widget.js")
    assert guessed_type in ("application/javascript", "text/javascript"), (
        f"Expected a JavaScript MIME type for .js files, got {guessed_type!r} -- "
        "a browser will refuse to execute a <script type=module> served with "
        "this Content-Type, which is exactly the 'chat popup opens but stays "
        "blank, no visible error' bug this test guards against."
    )


def test_app_import_forces_css_mime_type():
    import app.main  # noqa: F401

    guessed_type, _ = mimetypes.guess_type("querymate-widget.css")
    assert guessed_type == "text/css"
