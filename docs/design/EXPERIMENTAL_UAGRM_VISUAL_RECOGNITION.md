# Experimental UAGRM visual recognition

This optional photo flow combines the local CLIP classifier with OpenAI. It is disabled by default and is not a reliable identification or navigation system.

## Operation

- `UAGRM_VISUAL_ENABLED=1` enables the endpoint; leave it disabled until the deployment and cost risks are accepted.
- The existing `OPENAI_API_KEY` is read only by the backend. The client signs in and confirms each transfer to OpenAI.
- `python manage.py seed_visual_user --username <name>` creates an ordinary development-only account after prompting for its password. It refuses to overwrite an existing user. The command does not assign staff or superuser privileges.
- The login endpoint is `POST /api/infraestructura/login/`; the visual endpoint requires the resulting token and explicit per-photo consent. Token authentication requires the Django `authtoken` migrations.
- The endpoint reads model files from `backend/var/clip-uagrm` and the classifier and photo references from `backend/var/recognition_uagrm`. These local files are outside Git and must be provisioned separately.
- Each analysis sends the query photo and every reference photo of the classifier's top three candidates to OpenAI (up to 18 references with the current dataset). Cost and latency grow with the number of references.
- OpenAI is asked for a structured selection using candidate identifiers or an explicit abstention. Invalid provider responses are treated as errors, not as successful abstentions; this does not establish recognition accuracy.
- `backend/infraestructura/data/visual_modules.json` links classifier labels to catalog codes (225, 236 FICCT, 244, 264, 265, Humanidades and Contaduría). 225 was identified by the owner on the map; 236 and 244 match the OSM `addr:housenumber` tag; none is field-verified. Linked candidates carry that element's geometry, source and verification status. The catalog elements come from `fetch_osm_infrastructure` and `import_infrastructure --apply`.
- Results are unverified suggestions. The previously observed exploratory evaluation was 11/38; unknown buildings have not been evaluated.

## Safety and limitations

- The temporary per-process cap of ten attempts per hour is not a durable spending limit: it resets and does not coordinate multiple processes. Development credentials requested by the owner are weak; do not expose the service publicly with them. Set a provider-side budget and use strong credentials for any deployment.
- Production photo requests require HTTPS. Photos are re-encoded without metadata before they are sent to OpenAI; the provider's applicable data policies still apply.
- The model is loaded lazily and may require significant memory and startup time. The Docker image installs CPU inference dependencies; recreating the container requires rebuilding it.
- The visual flow never marks a candidate as verified, derives a geographic location, or replaces the existing OCR sign search.
- Reference images and labels must have authorized reuse. The model weights and classifier are not included in the repository.
