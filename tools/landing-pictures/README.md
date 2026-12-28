# Landing page pictures

`capture.mjs` takes the app pictures on the landing page from the real web app,
in light and dark, and saves them as WebP in `apps/web/public/media/landing/`.
Run it again whenever those screens change:

    TINSEL_PYTHON=.venv/bin/python node tools/landing-pictures/capture.mjs

It starts its own throwaway API (`tools/e2e/serve_api.py`) and web app, so
nothing real is touched. It needs Python with the `api` extra, `npm ci` in
`apps/web`, Playwright with Chromium, and FFmpeg with WebP.

Everyone in the pictures is simulated: the student "Amaka Obi" and the demo
school's students.

## The two photos

`hero-*.webp` and `student-*.webp` are photos of people, not made by the script.
Both are free for commercial use under the [Unsplash licence](https://unsplash.com/license):

- `hero`: [photo](https://unsplash.com/photos/young-woman-smiling-while-working-on-a-laptop-XiKj4-d3hYo) by Fotografía Editorial
- `student`: [photo](https://unsplash.com/photos/a-smiling-student-with-backpack-and-books-walks-outside-dPQBwZ6d-NU) by Oluwaseyi Akinlolu

They are not Tinsel users, so no text should suggest they are. Any new photo of
students must show them confident, in a modern, well-kept place: never in a
setting that makes Nigerian students look poor. Check the background too.
