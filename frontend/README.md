# QSTL frontend

Static, no-build frontend made with HTML, CSS and JavaScript. Open `index.html` through a local static server rather than directly as a `file://` page.

## Run locally

Start the Django backend as usual, then serve this folder on a CORS-allowed development origin (the backend defaults allow ports 5000 and 5500):

```powershell
py -m http.server 5500
```

Open `http://127.0.0.1:5500`. The frontend calls `http://127.0.0.1:8000/api/v1` for the existing account endpoints. To use a different API root, set `localStorage.qstl_api_base` to the URL ending in `/api/v1` in the browser developer console, then reload.

## Pages

Home, products and product detail, services and service detail, about, team and member profiles, contact, sign in, registration, forgot/reset password, privacy, terms, shipping and refund policies. The product list includes search, category/availability filters, sorting, pagination, a browser-local wishlist and browser-local review demo.

## Backend integration notes

- Login, registration, forgot password and password reset use the Django endpoints under `/api/v1/auth/`.
- The current backend does not yet expose public catalogue, service, team, CMS or enquiry APIs. Their frontend content is sample data in `app.js`; product, service, team and policy information should be connected to the API when those endpoints are available.
- The contact form opens an email draft because no enquiry endpoint is currently exposed.
- The homepage content manager at `#/admin` is a local preview. It saves section visibility, title, description and ordering only in the current browser and does not publish to the server.
- Product prices, product specifications, reviews and shipping/policy wording are illustrative. Confirm actual commercial and legal content before publishing.

## Email links
The backend emails `verify-email.html?token=…` and `reset-password.html?token=…` (built from `FRONTEND_URL`). Those small redirect pages forward to the hash routes `#/verify-email` and `#/reset-password` in `index.html`.

## Settings (superusers)
Sign in at `#/staff-login` and use the gear icon in the header. The page (`#/settings`) is generated from the Django admin registrations through `/api/v1/manage/`. Administrators themselves are still managed from the command line.
