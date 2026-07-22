# Images

The interface uses inline SVG (in `templates/partials/navbar.html`,
`footer.html`, and the homepage hero) instead of raster PNGs for the logo,
hero illustration, and chatbot icon. This keeps the UI crisp at any size and
avoids shipping binary placeholder images that would need to be replaced
before real use.

`logo.svg` in this folder is a standalone copy of the brand mark used in the
navbar, in case you want a favicon or a source file for a real `logo.png`.

If you'd like to swap in your own raster assets:

1. Add `logo.png`, `hero.png`, `chatbot.png` (or any icons you like) to this folder.
2. Reference them with `{{ url_for('static', filename='images/your-file.png') }}`
   inside the relevant template.
