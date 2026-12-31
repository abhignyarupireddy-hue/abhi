# Putting the desk online

The submission needs a live link. The app is a single container: it listens on `PORT` and needs no keys or database.

**Hugging Face Spaces** (Docker Space)

1. Create a Space, choose the *Docker* SDK.
2. Put this at the top of the Space's README.md:

       ---
       title: Invoice review desk
       sdk: docker
       app_port: 7860
       ---

3. Upload everything here except `.venv`, `runtime` and the candidate guide PDF.

**Any other Docker host** (Render, Railway, Fly): build from the `Dockerfile` and set `PORT` to what the host expects.

Before you share the link:

- Anyone with it can upload PDFs, see the shared history and clear it. Use only made-up invoices.
- Run one scanned sample after deploying. OCR needs memory; very small free instances may be too small.
- History is stored inside the container, so a restart empties it. Press *Run every invoice* to refill the dashboard.

The Docker build has not been tried on this machine.
