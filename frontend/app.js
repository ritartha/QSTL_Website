const API_BASE = (localStorage.getItem("qstl_api_base") || "http://127.0.0.1:8000/api/v1").replace(/\/+$/, "");
const STORE_KEYS = { wishlist: "qstl_wishlist", sections: "qstl_home_sections", reviews: "qstl_reviews" };

let products = [];
let productsLoaded = false;
let productsError = "";
const AVAILABILITY_LABELS = ["In stock", "Made to order", "Coming soon", "Out of stock"];

function mapProduct(item) {
  const images = item.images || [];
  const primary = images.find(image => image.is_primary) || images[0];
  const toNumber = value => (value === null || value === undefined ? null : Number(value));
  return {
    id: item.slug, name: item.name, sku: item.sku, category: item.category, categorySlug: item.category_slug,
    price: toNumber(item.base_price), discount: toNumber(item.discount_price), rfq: item.purchase_mode === "rfq",
    availability: item.availability_label, delivery: item.delivery_estimate || "Confirmed with your quotation",
    warranty: item.warranty || "Confirmed with your quotation", badge: item.is_featured ? "Featured" : item.category,
    desc: item.short_description || item.description || "", longDesc: item.description || item.short_description || "",
    specs: item.specifications || {}, image: primary ? primary.url : "", imageAlt: primary ? primary.alt_text : "",
    related: item.related || [], featured: item.is_featured
  };
}
async function loadProducts(force = false) {
  if (productsLoaded && !force) return;
  try {
    let url = `${API_BASE}/products/?page_size=100`;
    const rows = [];
    while (url) {
      const response = await fetch(url);
      if (!response.ok) throw new Error("The catalogue could not be loaded.");
      const body = await response.json();
      rows.push(...body.results);
      url = body.next;
    }
    products = rows.map(mapProduct);
    productsLoaded = true;
    productsError = "";
  } catch (error) {
    productsError = String(error.message).includes("Failed to fetch") ? `Cannot reach ${API_BASE}. Start the Django API and confirm CORS allows this frontend origin.` : error.message;
  }
}

const services = [
  { id: "system-design", title: "Custom system design", icon: "⌘", summary: "Purpose-built equipment around your process, sample geometry and lab constraints.", detail: "From process requirements to instrument architecture, our engineering team works with your researchers to scope the right configuration. We can support thermal, gas-delivery, chamber and control-system design." },
  { id: "automation", title: "Process automation", icon: "⟳", summary: "Reliable control and instrumentation for repeatable research workflows.", detail: "We help connect sensors, process controllers and data capture into practical lab automation. Each engagement is scoped around your equipment, safety requirements and experimental workflow." },
  { id: "installation", title: "Installation & commissioning", icon: "⌖", summary: "On-site setup, commissioning and operator handover for your new system.", detail: "Our commissioning process includes installation coordination, system checks, operator orientation and handover documentation to help your team get started confidently." },
  { id: "application-support", title: "Application support", icon: "◉", summary: "Technical guidance to help translate materials questions into experiments.", detail: "Discuss process setup, experimental planning, system configuration and practical troubleshooting with our scientific and engineering team." },
  { id: "maintenance", title: "Maintenance & upgrades", icon: "⚙", summary: "Keep equipment dependable with planned service and upgrade options.", detail: "We provide service planning, component replacement and upgrade scoping to extend system usefulness as your research needs evolve." },
  { id: "training", title: "User training", icon: "▣", summary: "Practical training for safe operation and confident day-to-day use.", detail: "Training sessions can be tailored to the system configuration and experience level of your operators, with emphasis on safe operation and routine workflows." }
];

let team = [];
let teamLoaded = false;
let teamError = "";
async function loadTeam() {
  if (teamLoaded) return;
  try {
    const response = await fetch(`${API_BASE}/team/`);
    if (!response.ok) throw new Error("The team could not be loaded.");
    team = (await response.json()).map(member => ({
      id: member.slug, name: member.name, role: member.designation, bio: member.bio, photo: member.photo,
      initials: member.name.split(/\s+/).filter(word => /^\p{L}/u.test(word) && !/^(dr|mr|ms|mrs|prof)\.?$/i.test(word)).slice(0, 2).map(word => word[0].toUpperCase()).join("")
    }));
    teamLoaded = true;
    teamError = "";
  } catch (error) {
    teamError = String(error.message).includes("Failed to fetch") ? `Cannot reach ${API_BASE}.` : error.message;
  }
}
function teamPhoto(person) {
  return `<div class="team-photo">${person.photo ? `<img class="team-image" src="${htmlEscape(person.photo)}" alt="${htmlEscape(person.name)}" loading="lazy">` : `<span>${htmlEscape(person.initials)}</span>`}</div>`;
}
function teamGrid() {
  return team.map(teamCard).join("") || `<div class="empty-state">${htmlEscape(teamError || "Our team profiles will be published soon.")}</div>`;
}

const sectionDefaults = [
  ["hero", "Science, engineered forward", "A better way to build what comes next.", true],
  ["intro", "Research deserves better tools.", "QSTL builds research systems with scientists, engineers and ambitious ideas in mind.", true],
  ["products", "Purpose-built for discovery.", "Meet the QSTL CVD platforms.", true],
  ["tiers", "A platform for every stage of research.", "Start focused. Grow your process.", true],
  ["technology", "Built around your process.", "Systems that put control, clarity and repeatability at the centre.", true],
  ["why", "A partner in progress.", "Support that stays with you from first conversation to first experiment.", true],
  ["capabilities", "Engineering that understands the lab.", "Thoughtful design across mechanics, controls and applications.", true],
  ["services", "More than a system.", "Expert help through design, installation and beyond.", true],
  ["team", "People behind the platform.", "Meet the people working alongside your research.", true],
  ["applications", "Tools for questions worth asking.", "Enabling research across emerging materials and technologies.", true],
  ["testimonials", "Built with researchers, for researchers.", "A trusted partner for hands-on scientific work.", true],
  ["announcements", "From the QSTL lab.", "Updates, ideas and milestones from our team.", true],
  ["contact", "Have a research challenge in mind?", "Tell us what you are working on. We would love to hear from you.", true]
].map(([id, title, description, enabled], order) => ({ id, title, description, enabled, order }));

function getSections() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORE_KEYS.sections) || "null");
    if (Array.isArray(saved)) return saved;
  } catch (error) {
    console.warn("Could not read saved homepage settings.", error);
  }
  return sectionDefaults.map(section => ({ ...section }));
}

function htmlEscape(value = "") {
  return String(value).replace(/[&<>"']/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);
}
function money(value) { return value === null || value === undefined ? "Price on request" : `₹${Number(value).toLocaleString("en-IN")}`; }
function getWishlist() {
  try { return JSON.parse(localStorage.getItem(STORE_KEYS.wishlist) || "[]"); } catch { return []; }
}
function toggleWishlist(id) {
  const list = getWishlist();
  const next = list.includes(id) ? list.filter(item => item !== id) : [...list, id];
  localStorage.setItem(STORE_KEYS.wishlist, JSON.stringify(next));
  render();
}
let toastTimer;
function toast(message) {
  const el = document.getElementById("toast");
  el.textContent = message;
  el.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("show"), 2800);
}
function section(id) { return getSections().find(item => item.id === id) || sectionDefaults.find(item => item.id === id); }
function titleFor(id, fallback) { return htmlEscape(section(id)?.title || fallback); }
function descFor(id, fallback) { return htmlEscape(section(id)?.description || fallback); }
function activeSections() { return new Set(getSections().filter(item => item.enabled).map(item => item.id)); }
function productVisual(product, small = false) {
  return `<div class="product-visual">
    <span class="product-badge">${htmlEscape(product.badge || product.category)}</span>
    <button class="wish-button ${getWishlist().includes(product.id) ? "active" : ""}" type="button" data-wish="${htmlEscape(product.id)}" aria-label="Toggle wishlist">${getWishlist().includes(product.id) ? "♥" : "♡"}</button>
    ${product.image ? `<img class="product-image" src="${htmlEscape(product.image)}" alt="${htmlEscape(product.imageAlt || product.name)}" loading="lazy">` : `<div class="product-object"></div>`}
    <span class="visual-label">QSTL / ${htmlEscape(product.sku)}</span>
  </div>`;
}
function productCard(product) {
  return `<article class="product-card">
    ${productVisual(product)}
    <div class="product-info">
      <span class="meta">${htmlEscape(product.category)} · ${htmlEscape(product.sku)}</span>
      <h3><a href="#/products/${encodeURIComponent(product.id)}">${htmlEscape(product.name)}</a></h3>
      <p>${htmlEscape(product.desc)}</p>
      <div class="price-row"><span class="price">${money(product.discount ?? product.price)}${product.discount ? `<del>${money(product.price)}</del>` : ""}</span><a class="arrow-link" href="#/products/${encodeURIComponent(product.id)}" aria-label="View product">↗</a></div>
    </div>
  </article>`;
}
function serviceCard(item, index) {
  return `<a class="service-card" href="#/services/${encodeURIComponent(item.id)}"><span class="service-number">0${index + 1} / QSTL SERVICE</span><span class="service-icon">${item.icon}</span><h3>${htmlEscape(item.title)}</h3><p>${htmlEscape(item.summary)}</p><span class="text-link">Explore service →</span></a>`;
}
function teamCard(person) {
  return `<a class="team-card" href="#/team/${encodeURIComponent(person.id)}">${teamPhoto(person)}<div class="team-copy"><h3>${htmlEscape(person.name)}</h3><p>${htmlEscape(person.role)}</p></div></a>`;
}
function updateHeaderAuth() {
  const slot = document.getElementById("auth-link");
  if (!slot) return;
  const profileLink = document.getElementById("profile-link");
  let user = {};
  try { user = JSON.parse(localStorage.getItem("qstl_user") || "{}"); } catch { /* ignore */ }
  if (localStorage.getItem("qstl_access")) {
    if (profileLink) profileLink.hidden = false;
    slot.textContent = "Sign out";
    slot.setAttribute("href", "#/login");
    slot.title = user.email || "";
    slot.onclick = async event => { event.preventDefault(); await signOut(); };
  } else {
    if (profileLink) profileLink.hidden = true;
    slot.textContent = "Sign in";
    slot.setAttribute("href", "#/login");
    slot.title = "";
    slot.onclick = null;
  }
}
async function signOut() {
  const access = localStorage.getItem("qstl_access");
  const refresh = localStorage.getItem("qstl_refresh");
  try {
    if (access && refresh) await fetch(`${API_BASE}/${localStorage.getItem("qstl_role") === "admin" ? "admin-auth" : "auth"}/logout/`, { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${access}` }, body: JSON.stringify({ refresh }) });
  } catch { /* tokens are cleared locally regardless */ }
  ["qstl_access", "qstl_refresh", "qstl_user", "qstl_role"].forEach(key => localStorage.removeItem(key));
  updateHeaderAuth();
  toast("You have been signed out.");
  location.hash = "#/";
}
function headerFooter() {
  updateHeaderAuth();
  document.getElementById("site-footer").innerHTML = `<footer class="site-footer">
    <div class="footer-top">
      <div class="footer-brand"><a class="brand" href="#/"><img class="brand-mark" src="assets/logo-light.svg" alt="" width="44" height="44"><span class="brand-name">QSTL<small>QUANTA SCIENTIFIC TECHNOLAB</small></span></a><p>Thoughtful instruments and engineering for the next generation of scientific discovery.</p></div>
      <div class="footer-col"><strong>Explore</strong><a href="#/products">Products</a><a href="#/services">Services</a><a href="#/about">About QSTL</a><a href="#/team">Our team</a></div>
      <div class="footer-col"><strong>Help & support</strong><a href="#/contact">Contact us</a><a href="#/shipping-policy">Shipping & delivery</a><a href="#/refund-policy">Refunds & cancellations</a><a href="${localStorage.getItem("qstl_access") ? "#/profile" : "#/login"}">My account</a></div>
      <div class="footer-col"><strong>Legal</strong><a href="#/privacy-policy">Privacy policy</a><a href="#/terms">Terms & conditions</a><span>Odisha, India</span><a href="mailto:hello@qstl.in">hello@qstl.in</a></div>
    </div>
    <div class="footer-bottom"><span>© ${new Date().getFullYear()} Quanta Scientific TechnoLab. All rights reserved.</span><span><a href="#/admin">Content manager</a> · Made for discovery.</span></div>
  </footer>`;
}
function homePage() {
  const enabled = activeSections();
  const sectionHtml = {
    hero: `<section class="hero"><div class="hero-copy"><span class="eyebrow">Advanced research systems · India</span><h1>${titleFor("hero", "Science, engineered forward.")}</h1><p>${descFor("hero", "Purpose-built CVD systems and engineering for research that moves the world forward.")}</p><div class="hero-buttons"><a class="button button-dark" href="#/products">Explore our systems <span>↗</span></a><a class="text-link" href="#/about">Discover QSTL</a></div><div class="hero-note"><span class="dot"></span><span><b>Built for your lab.</b> Designed around your research.</span></div></div><div class="hero-art" aria-label="Illustration of a QSTL CVD system"><div class="machine"><div class="machine-top"></div><div class="machine-display"></div><div class="machine-chamber"></div><div class="machine-controls"></div></div><div class="floating-chip"><b>Designed with intent</b>Precision engineering · Research ready</div></div></section><div class="trust-row"><span>ENGINEERED FOR AMBITIOUS RESEARCH</span><b>Materials science</b><b>Semiconductors</b><b>Nanotechnology</b><b>Advanced coatings</b></div>`,
    intro: `<section class="section"><div class="intro-grid"><div><span class="eyebrow">Who we are</span><h2>${titleFor("intro", "Research deserves better tools.")}</h2></div><div><p>${descFor("intro", "Quanta Scientific TechnoLab brings scientific thinking and hands-on engineering together to build instruments that make advanced research more accessible. We partner with laboratories to turn ambitious ideas into practical, dependable systems.")}</p><a class="text-link" href="#/about">Get to know QSTL ↗</a><div class="stat-grid"><div class="stat"><strong>01</strong><span>Curiosity comes first</span></div><div class="stat"><strong>360°</strong><span>Engineering perspective</span></div><div class="stat"><strong>∞</strong><span>Room to explore</span></div></div></div></div></section>`,
    products: `<section class="section section-tight"><div class="section-heading-row"><div class="section-heading"><span class="eyebrow">Featured systems</span><h2>${titleFor("products", "Purpose-built for discovery.")}</h2><p>${descFor("products", "Meet the QSTL CVD platforms, designed to support the way research really happens.")}</p></div><a class="text-link" href="#/products">View all products ↗</a></div><div class="product-grid">${[...products].sort((a, b) => Number(b.featured) - Number(a.featured)).slice(0, 3).map(productCard).join("") || `<div class="empty-state">${htmlEscape(productsError || "No products are listed yet. Please check back soon.")}</div>`}</div></section>`,
    tiers: `<section class="section tiers"><div class="section-heading"><span class="eyebrow">Find your platform</span><h2>${titleFor("tiers", "A platform for every stage of research.")}</h2><p>${descFor("tiers", "From the first experiment to advanced process development, choose a platform that fits your next question.")}</p></div><div class="tier-grid"><article class="tier"><span class="tier-number">01 / START</span><h3>QSTL Lite</h3><p>Compact essentials for focused lab-scale experimentation.</p><a href="#/products">Explore Lite ↗</a></article><article class="tier"><span class="tier-number">02 / GROW</span><h3>QSTL Standard</h3><p>Flexible control and room to expand your research workflow.</p><a href="#/products">Explore Standard ↗</a></article><article class="tier"><span class="tier-number">03 / ADVANCE</span><h3>QSTL Pro</h3><p>Configurable performance for demanding research programs.</p><a href="#/products">Explore Pro ↗</a></article></div></section>`,
    technology: `<section class="section"><div class="section-heading"><span class="eyebrow">Our approach</span><h2>${titleFor("technology", "Built around your process.")}</h2><p>${descFor("technology", "Every system starts with a better question: what does your research actually need?")}</p></div><div class="feature-grid"><article class="feature"><span class="feature-icon">⌁</span><h3>Process-first design</h3><p>Configurations shaped around real research workflows, not one-size-fits-all assumptions.</p></article><article class="feature"><span class="feature-icon">◉</span><h3>Clarity in control</h3><p>Thoughtful interfaces and instrumentation make essential process information easier to work with.</p></article><article class="feature"><span class="feature-icon">↗</span><h3>Built to evolve</h3><p>Practical system architecture that can grow alongside the questions your team asks.</p></article></div></section>`,
    why: `<section class="split-band"><div class="split-art"><div class="orbit-core">QSTL / LAB</div></div><div class="split-copy"><span class="eyebrow">Why QSTL</span><h2>${titleFor("why", "A partner in progress.")}</h2><p>${descFor("why", "We bring engineering, scientific context and responsive support together. The result is a more collaborative path from your research need to a working system.")}</p><a class="text-link" href="#/about">What makes us different ↗</a></div></section>`,
    capabilities: `<section class="section"><div class="section-heading"><span class="eyebrow">Engineering capabilities</span><h2>${titleFor("capabilities", "Engineering that understands the lab.")}</h2><p>${descFor("capabilities", "An integrated team helps bring mechanical design, process control and practical usability together.")}</p></div><div class="feature-grid"><article class="feature"><span class="feature-icon">⌗</span><h3>Mechanical systems</h3><p>Chambers, fixtures and equipment designed for dependable laboratory use.</p></article><article class="feature"><span class="feature-icon">⌘</span><h3>Controls & automation</h3><p>Instrumentation and control solutions shaped around process requirements.</p></article><article class="feature"><span class="feature-icon">⚗</span><h3>Application thinking</h3><p>Scientific context helps translate research goals into practical configurations.</p></article></div></section>`,
    services: `<section class="section section-tight"><div class="section-heading-row"><div class="section-heading"><span class="eyebrow">How we help</span><h2>${titleFor("services", "More than a system.")}</h2><p>${descFor("services", "Expert support at every stage, from the first sketch to the next experiment.")}</p></div><a class="text-link" href="#/services">All services ↗</a></div><div class="service-grid">${services.slice(0, 3).map(serviceCard).join("")}</div></section>`,
    team: `<section class="section section-tight"><div class="section-heading-row"><div class="section-heading"><span class="eyebrow">People & perspectives</span><h2>${titleFor("team", "People behind the platform.")}</h2><p>${descFor("team", "A multidisciplinary team working alongside researchers and their ideas.")}</p></div><a class="text-link" href="#/team">Meet the team ↗</a></div><div class="team-grid">${teamGrid()}</div></section>`,
    applications: `<section class="section tiers"><div class="section-heading"><span class="eyebrow">Research applications</span><h2>${titleFor("applications", "Tools for questions worth asking.")}</h2><p>${descFor("applications", "QSTL platforms support research and process development in fast-moving fields.")}</p></div><div class="feature-grid"><article class="feature"><span class="feature-icon">◈</span><h3>2D materials</h3><p>Explore growth and process development for emerging material systems.</p></article><article class="feature"><span class="feature-icon">▦</span><h3>Semiconductors</h3><p>Support thin-film and materials research for next-generation devices.</p></article><article class="feature"><span class="feature-icon">✳</span><h3>Advanced coatings</h3><p>Investigate functional films, surface properties and process conditions.</p></article></div></section>`,
    testimonials: `<section class="section quote-section"><span class="eyebrow">From the research community</span><blockquote>“The most useful instrument is the one that lets you focus on the science. That's the standard we work toward, every day.”</blockquote><span class="quote-author">QSTL team · Research-led engineering</span></section>`,
    announcements: `<section class="section"><div class="section-heading"><span class="eyebrow">News & notes</span><h2>${titleFor("announcements", "From the QSTL lab.")}</h2><p>${descFor("announcements", "Ideas, updates and milestones from our team.")}</p></div><div class="announcement-grid"><article class="announcement"><time>RESEARCH · QSTL</time><h3>Designing research equipment around the user</h3><p>How collaborative engineering helps turn requirements into thoughtful systems.</p></article><article class="announcement"><time>PLATFORM · CVD</time><h3>Introducing the QSTL CVD platform family</h3><p>Three configurable starting points for materials research and process development.</p></article><article class="announcement"><time>COMMUNITY · QSTL</time><h3>Building better conversations with research teams</h3><p>What we learn when we start with the question, not the equipment.</p></article></div></section>`,
    contact: `<section class="cta-band"><div><h2>${titleFor("contact", "Have a research challenge in mind?")}</h2><p>${descFor("contact", "Tell us what you are working on. We would love to hear from you.")}</p></div><a class="button button-dark" href="#/contact">Start a conversation <span>↗</span></a></section>`
  };
  return [...getSections()].sort((a, b) => a.order - b.order).filter(item => enabled.has(item.id)).map(item => sectionHtml[item.id] || "").join("");
}
function pageHero(eyebrow, title, description) {
  return `<section class="page-hero"><span class="eyebrow">${eyebrow}</span><h1>${title}</h1><p>${description}</p></section>`;
}
function productsPage() {
  return `${pageHero("QSTL catalogue", "Research systems, made tangible.", "Explore our CVD platforms and carefully selected accessories.")}
    <section class="section section-tight"><div class="catalog-toolbar"><input class="field" id="product-search" type="search" placeholder="Search products or SKU…" aria-label="Search products"><select class="select" id="category-filter" aria-label="Filter by category"><option value="all">All categories</option>${[...new Set(products.map(product => product.category))].sort().map(name => `<option value="${htmlEscape(name)}">${htmlEscape(name)}</option>`).join("")}</select><select class="select" id="availability-filter" aria-label="Filter by availability"><option value="all">Any availability</option>${AVAILABILITY_LABELS.map(label => `<option value="${label}">${label}</option>`).join("")}</select><select class="select" id="sort-products" aria-label="Sort products"><option value="featured">Featured</option><option value="price-low">Price: low to high</option><option value="price-high">Price: high to low</option><option value="name">Name</option></select></div>
    <div class="catalog-layout"><aside class="filters"><h3>Browse</h3><label class="filter-option"><input type="checkbox" id="wishlist-only"> My wishlist (${getWishlist().length})</label><p style="font-size:11px">Need a configuration that isn't listed? <a class="text-link" href="#/contact">Talk to us</a></p></aside><div><div class="results-meta"><span id="results-count"></span><span>Prices in INR · taxes may apply</span></div><div class="product-grid" id="product-results"></div><div class="pagination" id="product-pagination"></div></div></div></section>`;
}
function attachCatalog() {
  const search = document.getElementById("product-search");
  if (!search) return;
  let page = 1;
  const update = () => {
    const query = search.value.trim().toLowerCase();
    const category = document.getElementById("category-filter").value;
    const availability = document.getElementById("availability-filter").value;
    const sort = document.getElementById("sort-products").value;
    const wishlistOnly = document.getElementById("wishlist-only").checked;
    let rows = products.filter(product => (!query || `${product.name} ${product.sku} ${product.desc}`.toLowerCase().includes(query)) && (category === "all" || product.category === category) && (availability === "all" || product.availability === availability) && (!wishlistOnly || getWishlist().includes(product.id)));
    if (sort === "price-low") rows.sort((a,b) => (a.discount ?? a.price ?? Infinity) - (b.discount ?? b.price ?? Infinity));
    if (sort === "price-high") rows.sort((a,b) => (b.discount ?? b.price ?? -1) - (a.discount ?? a.price ?? -1));
    if (sort === "name") rows.sort((a,b) => a.name.localeCompare(b.name));
    const totalPages = Math.max(1, Math.ceil(rows.length / 4));
    page = Math.min(page, totalPages);
    document.getElementById("results-count").textContent = `${rows.length} ${rows.length === 1 ? "product" : "products"} · page ${page} of ${totalPages}`;
    document.getElementById("product-results").innerHTML = rows.slice((page - 1) * 4, page * 4).map(productCard).join("") || `<div class="empty-state">${products.length ? "No products match those filters. Try changing your search." : "No products are listed yet. Please check back soon."}</div>`;
    document.getElementById("product-pagination").innerHTML = Array.from({length: totalPages}, (_,i) => `<button class="page-button ${page === i + 1 ? "active" : ""}" data-page="${i + 1}" type="button">${i + 1}</button>`).join("");
  };
  [search, document.getElementById("category-filter"), document.getElementById("availability-filter"), document.getElementById("sort-products"), document.getElementById("wishlist-only")].forEach(el => el.addEventListener("input", () => { page = 1; update(); }));
  document.getElementById("product-pagination").addEventListener("click", event => { const button = event.target.closest("[data-page]"); if (button) { page = Number(button.dataset.page); update(); } });
  update();
}
function productDetail(id) {
  const product = products.find(item => item.id === id);
  if (!product) return `${pageHero("Catalogue", "Product not found", "This product is not currently available.")}<section class="section"><a class="button button-dark" href="#/products">Back to products</a></section>`;
  const linked = products.filter(item => product.related.includes(item.id));
  const related = (linked.length ? linked : products.filter(item => item.id !== product.id && item.category === product.category)).slice(0, 3);
  const price = product.discount ?? product.price;
  return `<div class="breadcrumbs"><a href="#/">Home</a> / <a href="#/products">Products</a> / ${htmlEscape(product.name)}</div><section class="section section-tight"><div class="product-detail"><div>${productVisual(product)}</div><div class="detail-copy"><span class="eyebrow">${htmlEscape(product.category)} · ${htmlEscape(product.sku)}</span><h1>${htmlEscape(product.name)}</h1><p>${htmlEscape(product.longDesc)}</p><div class="detail-price">${money(price)} ${product.discount ? `<del>${money(product.price)}</del>` : ""}</div><span class="stock-note">● ${htmlEscape(product.availability)} · ${htmlEscape(product.delivery)}</span><div class="detail-actions"><button class="button button-dark" type="button" data-rfq="${htmlEscape(product.name)}">Request a quote <span>↗</span></button><button class="button button-light" type="button" data-wish="${htmlEscape(product.id)}">${getWishlist().includes(product.id) ? "♥ Saved" : "♡ Save"}</button></div><div class="tab-row"><button class="tab-button active" data-tab="specs">Specifications</button><button class="tab-button" data-tab="delivery">Delivery & warranty</button><button class="tab-button" data-tab="reviews">Reviews</button></div><div class="detail-tab-content" id="detail-tab-content">${specTable(product.specs)}</div><p style="font-size:10px">Prices and technical details should be confirmed with QSTL before purchase.</p></div></div></section>${related.length ? `<section class="section section-tight"><div class="section-heading"><span class="eyebrow">Keep exploring</span><h2>Related products.</h2></div><div class="product-grid">${related.map(productCard).join("")}</div></section>` : ""}`;
}
function specTable(specs) { if (!Object.keys(specs).length) return "<p>Specifications will be shared on request.</p>"; return `<table class="detail-table">${Object.entries(specs).map(([key,value]) => `<tr><th>${htmlEscape(key)}</th><td>${htmlEscape(value)}</td></tr>`).join("")}</table>`; }
function attachProductDetail(product) {
  const content = document.getElementById("detail-tab-content");
  if (!content) return;
  document.querySelectorAll("[data-tab]").forEach(button => button.addEventListener("click", () => {
    document.querySelectorAll("[data-tab]").forEach(item => item.classList.toggle("active", item === button));
    if (button.dataset.tab === "specs") content.innerHTML = specTable(product.specs);
    if (button.dataset.tab === "delivery") content.innerHTML = `<p><b>Estimated delivery:</b> ${htmlEscape(product.delivery)}</p><p><b>Warranty:</b> ${htmlEscape(product.warranty)}</p><p>Delivery schedule and warranty coverage are confirmed with your order quotation.</p>`;
    if (button.dataset.tab === "reviews") {
      const reviews = JSON.parse(localStorage.getItem(STORE_KEYS.reviews) || "{}")[product.id] || [];
      content.innerHTML = `${reviews.map(review => `<p>★★★★★ &nbsp; ${htmlEscape(review.text)} <small>— ${htmlEscape(review.name)}</small></p>`).join("") || "<p>No reviews yet. Be the first to share your experience.</p>"}<form id="review-form" class="review-form"><h3>Write a review</h3><div class="form-grid"><div class="form-field"><label for="review-name">Your name</label><input class="field" id="review-name" required></div><div class="form-field"><label for="review-rating">Rating</label><select class="select" id="review-rating"><option>5</option><option>4</option><option>3</option><option>2</option><option>1</option></select></div><div class="form-field full"><label for="review-text">Your review</label><textarea class="textarea" id="review-text" required></textarea></div></div><button class="button button-dark" type="submit">Submit review</button><p class="form-message">Reviews are saved in this browser demonstration only.</p></form>`;
      document.getElementById("review-form").addEventListener("submit", event => {
        event.preventDefault();
        const all = JSON.parse(localStorage.getItem(STORE_KEYS.reviews) || "{}");
        all[product.id] = [...(all[product.id] || []), { name: document.getElementById("review-name").value, text: document.getElementById("review-text").value, rating: document.getElementById("review-rating").value }];
        localStorage.setItem(STORE_KEYS.reviews, JSON.stringify(all));
        toast("Review saved in this browser.");
        attachProductDetail(product);
        document.querySelector('[data-tab="reviews"]').click();
      });
    }
  }));
  const quote = document.querySelector("[data-rfq]");
  if (quote) quote.addEventListener("click", () => { location.hash = `#/contact?product=${encodeURIComponent(quote.dataset.rfq)}`; });
}
function servicesPage() {
  return `${pageHero("QSTL services", "Expertise for every step.", "From custom system design to user training, our team helps you make the most of your research equipment.")}<section class="section"><div class="service-grid">${services.map(serviceCard).join("")}</div></section><section class="cta-band"><div><h2>Have a specific challenge?</h2><p>Let's figure out the right next step, together.</p></div><a class="button button-dark" href="#/contact">Talk with our team ↗</a></section>`;
}
function serviceDetail(id) {
  const item = services.find(service => service.id === id);
  if (!item) return `${pageHero("QSTL services", "Service not found", "Explore all QSTL services.")}<section class="section"><a class="button button-dark" href="#/services">All services</a></section>`;
  return `<div class="breadcrumbs"><a href="#/">Home</a> / <a href="#/services">Services</a> / ${htmlEscape(item.title)}</div><section class="section section-tight service-detail"><div><span class="eyebrow">QSTL service</span><h1>${htmlEscape(item.title)}</h1><p>${htmlEscape(item.detail)}</p><h2 style="font-size:26px;margin-top:35px">A collaborative process</h2><p>Each engagement begins with a conversation about your objectives, timeline and environment. We will work with you to define a practical scope and next steps before moving ahead.</p><a class="button button-dark" href="#/contact">Enquire about this service ↗</a></div><aside class="service-detail-aside"><span class="service-icon">${item.icon}</span><h3>Let's talk through your requirements.</h3><p>Tell us about your lab, project or equipment requirements and our team will be in touch.</p><a class="text-link" href="#/contact">Contact QSTL ↗</a></aside></section>`;
}
function aboutPage() {
  return `${pageHero("About QSTL", "Science is full of possibility. We build tools to explore it.", "Quanta Scientific TechnoLab brings scientific thinking and practical engineering together for research teams shaping what comes next.")}
    <section class="section"><div class="intro-grid"><div><span class="eyebrow">Our point of view</span><h2>Start with the question.</h2></div><div><p>We believe advanced research equipment should be thoughtfully designed, grounded in real laboratory needs and supported by people who understand the work. QSTL was built around this idea: listen closely, engineer carefully, and stay alongside the researchers using what we make.</p><p>Our work spans CVD platforms, custom instruments, process automation and technical support. Across every project, we aim to make sophisticated research workflows more approachable and dependable.</p></div></div></section>
    <section class="section tiers"><div class="section-heading"><span class="eyebrow">What guides us</span><h2>Curiosity, craft and collaboration.</h2></div><div class="feature-grid"><article class="feature"><span class="feature-icon">✳</span><h3>Stay curious</h3><p>Good engineering begins by asking better questions and understanding the science behind them.</p></article><article class="feature"><span class="feature-icon">⌘</span><h3>Build with care</h3><p>We value considered design, dependable systems and clear communication at every stage.</p></article><article class="feature"><span class="feature-icon">↗</span><h3>Work together</h3><p>Researchers and engineers make better things when they bring their expertise to the same table.</p></article></div></section>
    <section class="section"><div class="section-heading"><span class="eyebrow">Our people</span><h2>Meet the team.</h2></div><div class="team-grid">${teamGrid()}</div></section><section class="cta-band"><div><h2>Let's build something meaningful.</h2><p>Start a conversation with the QSTL team.</p></div><a class="button button-dark" href="#/contact">Get in touch ↗</a></section>`;
}
function teamPage() {
  return `${pageHero("People & perspectives", "A team shaped by science and engineering.", "Meet the people bringing research context, thoughtful design and technical expertise to QSTL.")}<section class="section"><div class="team-grid">${teamGrid()}</div></section>`;
}
function teamDetail(id) {
  const person = team.find(member => member.id === id);
  if (!person) return `${pageHero("QSTL team", "Profile not found", "Meet our team.")}<section class="section"><a class="button button-dark" href="#/team">Back to team</a></section>`;
  return `<div class="breadcrumbs"><a href="#/">Home</a> / <a href="#/team">Our team</a> / ${htmlEscape(person.name)}</div><section class="section team-profile">${teamPhoto(person)}<div><span class="eyebrow">QSTL team</span><h1>${htmlEscape(person.name)}</h1><p style="font-weight:700;color:#537b54">${htmlEscape(person.role)}</p><p>${htmlEscape(person.bio)}</p><p>At QSTL, we believe the best tools come from collaboration between the people who build them and the people who use them.</p><a class="text-link" href="#/contact">Connect with our team ↗</a></div></section>`;
}
function contactPage() {
  const requested = new URLSearchParams(location.hash.split("?")[1] || "").get("product") || "";
  return `${pageHero("Contact QSTL", "Tell us what you are working on.", "Questions about a system, service or research challenge? Start a conversation and our team will follow up.")}
    <section class="section"><div class="contact-grid"><div><span class="eyebrow">Reach our team</span><h2>Good work starts with a conversation.</h2><p>Share a little about your project and we will help you find the right next step.</p><div class="contact-detail"><span>Email</span><b><a href="mailto:hello@qstl.in">hello@qstl.in</a></b></div><div class="contact-detail"><span>Location</span><b>Odisha, India</b></div><div class="contact-detail"><span>Response time</span><b>We aim to reply within two business days</b></div></div><form class="form-card" id="contact-form"><h2 style="font-size:28px">Send an enquiry</h2><div class="form-grid"><div class="form-field"><label for="contact-name">Your name *</label><input class="field" id="contact-name" name="name" required></div><div class="form-field"><label for="contact-email">Email *</label><input class="field" id="contact-email" name="email" type="email" required></div><div class="form-field"><label for="contact-phone">Phone</label><input class="field" id="contact-phone" name="phone" type="tel"></div><div class="form-field"><label for="contact-org">Organisation</label><input class="field" id="contact-org" name="organisation"></div><div class="form-field full"><label for="contact-subject">What can we help with?</label><input class="field" id="contact-subject" name="subject" value="${htmlEscape(requested)}"></div><div class="form-field full"><label for="contact-message">Tell us a little more *</label><textarea class="textarea" id="contact-message" name="message" required></textarea></div></div><button class="button button-dark" type="submit">Send enquiry <span>↗</span></button><p class="form-message" id="contact-message-status">Contact form API is not connected yet. The form will prepare an email draft.</p></form></div></section>`;
}
const policyContent = {
  "privacy-policy": { title: "Privacy policy", subtitle: "How QSTL handles information shared through this demonstration website.", sections: [["Information you provide", "When you contact QSTL or create an account, you may provide details such as your name, email address, organisation and enquiry. Account details submitted through the connected API are handled by the backend service."], ["How information is used", "Information is used to respond to enquiries, provide requested services, support customer accounts and improve our communications. We do not sell personal information."], ["Cookies and browser storage", "This frontend uses browser local storage for demonstration wishlist, review and homepage-editor preferences. These values remain in your browser and are not submitted to the backend."], ["Data protection", "We take reasonable steps to protect information. Do not submit confidential research details or sensitive personal information through this demonstration site."], ["Your choices", "You can contact QSTL to ask about access, correction or deletion of information you have submitted."]]},
  "terms": { title: "Terms and conditions", subtitle: "Important information about product listings, enquiries and use of this demonstration website.", sections: [["Demonstration content", "Product descriptions, specifications, availability and pricing shown on this frontend are illustrative only and are not an offer to sell. Confirm all configurations, specifications, prices, taxes and lead times directly with QSTL."], ["Enquiries and quotations", "An enquiry submitted through this website does not create an order or contract. A purchase is subject to a written quotation, accepted terms and confirmation from QSTL."], ["Website use", "You agree to use this website lawfully and not to interfere with its operation or attempt unauthorized access."], ["Intellectual property", "Website text, visual design and QSTL brand elements are provided for this site experience. Do not reproduce or use them without permission."], ["Updates", "These terms may be updated as the website and QSTL services evolve."]]},
  "shipping-policy": { title: "Shipping and delivery policy", subtitle: "Delivery terms are confirmed for each order based on the equipment configuration and destination.", sections: [["Lead times", "Estimated lead times shown on product pages are indicative only. Made-to-order equipment may require additional manufacturing, testing and commissioning time. The confirmed schedule will be provided with the quotation."], ["Shipping costs", "Shipping, insurance, installation and applicable taxes are quoted according to the order and delivery location. Any standard charges will be detailed before order confirmation."], ["Delivery and receipt", "The customer is responsible for ensuring the delivery location is accessible and prepared for the equipment. Please inspect packaging on receipt and report visible transit damage promptly."], ["Installation", "Installation, commissioning and training are included only when expressly stated in the accepted quotation."], ["Contact", "For delivery questions, contact hello@qstl.in with your order or quotation reference."]]},
  "refund-policy": { title: "Refund and cancellation policy", subtitle: "Equipment orders may be configured or made to order; discuss any changes with QSTL as early as possible.", sections: [["Before an order is confirmed", "An enquiry or quotation request does not require payment. You may withdraw an enquiry at any time."], ["Order cancellation", "Cancellation eligibility and any applicable costs depend on the accepted quotation, customization and stage of manufacture. Contact QSTL in writing as soon as possible to request a cancellation."], ["Returns and defects", "If equipment arrives damaged or does not conform to the accepted specification, notify QSTL promptly with the order reference and supporting information. QSTL will review the matter under the applicable warranty and accepted terms."], ["Refunds", "Where a refund is approved, the method and timing will be communicated directly and processed in accordance with the accepted order terms and payment provider requirements."], ["Contact", "For cancellation or refund questions, email hello@qstl.in."]]}
};
function policyPage(key) {
  const policy = policyContent[key];
  return `${pageHero("Policies", policy.title, policy.subtitle)}<section class="section"><div class="policy-content"><p><b>Last updated:</b> ${new Date().toLocaleDateString("en-IN", { year: "numeric", month: "long", day: "numeric" })}</p>${policy.sections.map(([title, body]) => `<h2>${htmlEscape(title)}</h2><p>${htmlEscape(body)}</p>`).join("")}<p>Questions? <a class="text-link" href="#/contact">Contact QSTL ↗</a></p></div></section>`;
}
function authPage(type) {
  const config = {
    login: ["Welcome back.", "Sign in to your QSTL account.", "Sign in", `<div class="form-field"><label for="email">Email address</label><input class="field" id="email" name="email" type="email" autocomplete="email" required></div><div class="form-field"><label for="password">Password</label><input class="field" id="password" name="password" type="password" autocomplete="current-password" required></div>`, "auth/login/", `<p class="auth-foot"><a href="#/forgot-password">Forgot your password?</a></p><p class="auth-foot">New to QSTL? <a href="#/register">Create an account</a></p><p class="auth-foot">Staff or administrator? <a href="#/staff-login">Staff sign in</a></p>`],
    "staff-login": ["Staff & administrator access.", "Sign in with your superuser credentials.", "Staff sign in", `<div class="form-field"><label for="email">Email address</label><input class="field" id="email" name="email" type="email" autocomplete="email" required></div><div class="form-field"><label for="password">Password</label><input class="field" id="password" name="password" type="password" autocomplete="current-password" required></div>`, "admin-auth/login/", `<p class="auth-foot"><a href="#/login">Customer sign in</a></p>`],
    register: ["Make room for discovery.", "Create your customer account to connect with QSTL.", "Create account", `<div class="form-grid"><div class="form-field"><label for="first_name">First name *</label><input class="field" id="first_name" name="first_name" autocomplete="given-name" required></div><div class="form-field"><label for="last_name">Last name</label><input class="field" id="last_name" name="last_name" autocomplete="family-name"></div></div><div class="form-field"><label for="email">Email address *</label><input class="field" id="email" name="email" type="email" autocomplete="email" required></div><div class="form-field"><label for="password">Password *</label><input class="field" id="password" name="password" type="password" autocomplete="new-password" minlength="10" required><small>Use at least 10 characters and follow the password guidance.</small></div><div class="form-field"><label for="phone">Phone</label><input class="field" id="phone" name="phone" type="tel"></div><div class="form-field"><label for="account_type">Account type</label><select class="select" id="account_type" name="account_type"><option value="individual">Individual</option><option value="institution">Institution / University</option><option value="company">Company</option></select></div><div class="form-field"><label for="organisation">Organisation</label><input class="field" id="organisation" name="organisation"></div><div class="form-field"><label for="department">Department</label><input class="field" id="department" name="department"></div><div class="form-field"><label for="gstin">GSTIN</label><input class="field" id="gstin" name="gstin" maxlength="15" autocapitalize="characters"></div>`, "auth/register/", `<p class="auth-foot">Already registered? <a href="#/login">Sign in</a></p>`],
    "forgot-password": ["A fresh start, securely.", "Enter your email and we will send a password reset link if an account exists.", "Send reset link", `<div class="form-field"><label for="email">Email address</label><input class="field" id="email" name="email" type="email" autocomplete="email" required></div>`, "auth/forgot-password/", `<p class="auth-foot"><a href="#/login">Back to sign in</a></p>`],
    "reset-password": ["Choose a new password.", "Set a new password for your QSTL account.", "Update password", `<div class="form-field"><label for="password">New password</label><input class="field" id="password" name="password" type="password" autocomplete="new-password" minlength="10" required></div>`, "auth/reset-password/", `<p class="auth-foot"><a href="#/login">Back to sign in</a></p>`]
  }[type];
  return `<div class="auth-wrap"><section class="auth-side"><span class="eyebrow">QSTL / ${type === "staff-login" ? "STAFF ACCESS" : "CUSTOMER ACCOUNT"}</span><h1>${config[0]}</h1><p>${config[1]}</p></section><section class="auth-panel"><form class="form-card" id="auth-form"><h2>${config[2]}</h2>${config[3]}<button class="button button-dark" type="submit">${config[2]} <span>↗</span></button><p class="form-message" id="auth-message" aria-live="polite"></p>${config[5]}</form></section></div>`;
}
const authEndpoints = { "staff-login": "admin-auth/login/", login: "auth/login/", register: "auth/register/", "forgot-password": "auth/forgot-password/", "reset-password": "auth/reset-password/" };
function formatApiError(data) {
  if (data?.error?.fields) return Object.values(data.error.fields).flat().join(" ");
  return data?.error?.message || data?.detail || "The request could not be completed. Please try again.";
}
async function submitAuth(event, type) {
  const endpoint = authEndpoints[type];
  event.preventDefault();
  const form = event.currentTarget;
  const message = document.getElementById("auth-message");
  const data = Object.fromEntries(new FormData(form).entries());
  if (type === "reset-password") data.token = new URLSearchParams(location.hash.split("?")[1] || "").get("token") || new URLSearchParams(location.search).get("token") || "";
  message.textContent = "Sending…";
  message.className = "form-message";
  try {
    const response = await fetch(`${API_BASE}/${endpoint}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
    const body = response.status === 204 ? {} : await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(formatApiError(body));
    message.textContent = body.detail || (type === "staff-login" ? "Signed in as staff." : type === "register" ? "Account created. Check your email to verify your address." : type === "login" ? "Signed in successfully." : type === "reset-password" ? "Password updated. Please sign in." : "If that email is registered, a reset link has been sent.");
    message.classList.add("success");
    if (type === "login" || type === "staff-login") {
      localStorage.setItem("qstl_role", type === "staff-login" ? "admin" : "customer");
      localStorage.setItem("qstl_access", body.access);
      localStorage.setItem("qstl_refresh", body.refresh);
      localStorage.setItem("qstl_user", JSON.stringify(body.user || {}));
      updateHeaderAuth();
      setTimeout(() => { location.hash = "#/profile"; }, 800);
    }
  } catch (error) {
    message.textContent = error.message.includes("Failed to fetch") ? `Cannot reach ${API_BASE}. Start the Django API and confirm CORS allows this frontend origin.` : error.message;
    message.classList.add("error");
  }
}
function attachAuth(type) {
  const form = document.getElementById("auth-form");
  if (form) form.addEventListener("submit", event => submitAuth(event, type));
}
function verifyEmailPage() {
  return `<div class="auth-wrap"><section class="auth-side"><span class="eyebrow">QSTL / CUSTOMER ACCOUNT</span><h1>Verifying your email.</h1><p>One moment while we confirm your address.</p></section><section class="auth-panel"><div class="form-card"><h2>Email verification</h2><p class="form-message" id="verify-message" aria-live="polite">Verifying…</p><p class="auth-foot"><a href="#/login">Go to sign in</a></p></div></section></div>`;
}
async function attachVerifyEmail() {
  const message = document.getElementById("verify-message");
  const token = new URLSearchParams(location.hash.split("?")[1] || "").get("token");
  if (!token) { message.textContent = "This verification link is missing its token."; message.classList.add("error"); return; }
  try {
    const response = await fetch(`${API_BASE}/auth/verify-email/`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token }) });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(formatApiError(body));
    message.textContent = body.detail || "Email verified.";
    message.classList.add("success");
  } catch (error) {
    message.textContent = error.message.includes("Failed to fetch") ? `Cannot reach ${API_BASE}.` : error.message;
    message.classList.add("error");
  }
}
async function authedFetch(path, options = {}) {
  const role = localStorage.getItem("qstl_role") === "admin" ? "admin-auth" : "auth";
  const call = () => fetch(`${API_BASE}/${path}`, { ...options, headers: { "Content-Type": "application/json", Authorization: `Bearer ${localStorage.getItem("qstl_access")}` } });
  let response = await call();
  if (response.status === 401 && localStorage.getItem("qstl_refresh")) {
    const refreshed = await fetch(`${API_BASE}/${role}/refresh/`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh: localStorage.getItem("qstl_refresh") }) });
    if (refreshed.ok) {
      const tokens = await refreshed.json();
      localStorage.setItem("qstl_access", tokens.access);
      localStorage.setItem("qstl_refresh", tokens.refresh);
      response = await call();
    }
  }
  return response;
}
function profilePage() {
  return `<section class="account-wrap"><div class="account-card" id="profile-card"><p class="form-message account-body">Loading your profile…</p></div></section>`;
}
function badge(label, tone, icon) { return `<span class="role-badge ${tone}">${svgIcon(icon)}${htmlEscape(label)}</span>`; }
function svgIcon(name) {
  const paths = {
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/>',
    shield: '<path d="M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z"/>',
    star: '<path d="M12 3l3 6 6 1-4.5 4.5 1 6.500-5.500-3-5.500 3 1-6.500L3 10l6-1z"/>',
    mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>'
  };
  return `<svg viewBox="0 0 24 24" aria-hidden="true">${paths[name]}</svg>`;
}
function verifiedTick(user) {
  const tone = user.is_staff || user.is_superuser ? "tick-blue" : user.is_email_verified ? "tick-green" : "";
  if (!tone) return "";
  const label = tone === "tick-blue" ? "Verified QSTL team member" : "Verified customer";
  return `<svg class="verified-tick ${tone}" viewBox="0 0 24 24" role="img" aria-label="${label}"><title>${label}</title><path d="M12 1l2.600 2.100 3.300-.200 1 3.200 2.800 1.800-1.200 3.100 1.200 3.100-2.800 1.800-1 3.200-3.300-.200L12 23l-2.600-2.100-3.300.200-1-3.200-2.800-1.800L3.500 13 2.300 9.900l2.800-1.800 1-3.200 3.300.200z"/><path class="tick-mark" d="M7.500 12.200l3 3 6-6.200"/></svg>`;
}
function formatDate(value) {
  return value ? new Date(value).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "";
}
async function attachProfile() {
  const card = document.getElementById("profile-card");
  if (!localStorage.getItem("qstl_access")) { location.hash = "#/login"; return; }
  const isAdmin = localStorage.getItem("qstl_role") === "admin";
  try {
    const response = await authedFetch(isAdmin ? "admin-auth/session/" : "me/");
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      if (response.status === 401) { ["qstl_access", "qstl_refresh", "qstl_user", "qstl_role"].forEach(key => localStorage.removeItem(key)); updateHeaderAuth(); location.hash = isAdmin ? "#/staff-login" : "#/login"; return; }
      throw new Error(formatApiError(body));
    }
    renderProfile(card, body, isAdmin);
  } catch (error) {
    card.innerHTML = `<p class="form-message error account-body">${htmlEscape(error.message.includes("Failed to fetch") ? `Cannot reach ${API_BASE}.` : error.message)}</p>`;
  }
}
function renderProfile(card, user, isAdmin) {
  const profile = user.profile || {};
  const team = user.is_staff || user.is_superuser;
  const name = [user.first_name, user.last_name].filter(Boolean).join(" ") || user.email.split("@")[0];
  const role = user.is_superuser ? "Administrator" : user.is_staff ? "Staff" : "Customer";
  const type = String(profile.account_type || "").replace(/_/g, " ").replace(/^./, c => c.toUpperCase());
  const badges = [badge(role, user.is_superuser ? "badge-super" : user.is_staff ? "badge-staff" : "badge-customer", user.is_superuser ? "star" : user.is_staff ? "shield" : "user")];
  if (!team) badges.push(badge(user.is_email_verified ? "Email verified" : "Email not verified", user.is_email_verified ? "badge-customer" : "badge-warn", "mail"));
  const stats = [["Member since", formatDate(user.date_joined)], ["Last sign in", formatDate(user.last_login)], ["Access level", role], ["Account type", type]].filter(item => item[1]);
  const avatar = profile.avatar ? `<img src="${htmlEscape(profile.avatar)}" alt="">` : htmlEscape(name.charAt(0).toUpperCase());
  const field = (key, label, value, extra = "") => `<div class="form-field"><label for="pf-${key}">${label}</label><input class="field" id="pf-${key}" name="${key}" value="${htmlEscape(value || "")}" ${extra}></div>`;
  const form = isAdmin ? "" : `<div class="account-section"><div><h3>Your details</h3><p>Keep your name and contact information up to date.</p></div><form id="profile-form" class="account-form">${field("first_name", "First name", user.first_name, "required")}${field("last_name", "Last name", user.last_name)}${user.profile ? field("phone", "Phone", profile.phone, 'type="tel"') + field("organisation", "Organisation", profile.organisation) + field("department", "Department", profile.department) : ""}<div class="account-actions"><button class="button button-dark button-small" type="submit">Save changes</button><p class="form-message" id="profile-message" aria-live="polite"></p></div></form></div>`;
  card.innerHTML = `<div class="account-cover"></div><div class="account-body">
    <div class="account-avatar">${avatar}</div>
    <h1 class="account-name">${htmlEscape(name)} ${verifiedTick(user)}</h1>
    <p class="account-email">${htmlEscape(user.email)}</p>
    <div class="badge-row">${badges.join("")}</div>
    <dl class="account-stats">${stats.map(([label, value]) => `<div><dt>${label}</dt><dd>${htmlEscape(value)}</dd></div>`).join("")}</dl>
    ${form}
    <div class="account-section account-signout"><div><h3>Sign out</h3><p>End your session on this device.</p></div><button class="button button-light button-small" id="profile-signout" type="button">Sign out</button></div>
  </div>`;
  document.getElementById("profile-signout").addEventListener("click", signOut);
  document.getElementById("profile-form")?.addEventListener("submit", async event => {
    event.preventDefault();
    const message = document.getElementById("profile-message");
    const { first_name, last_name, ...details } = Object.fromEntries(new FormData(event.currentTarget));
    const payload = { first_name, last_name };
    if (user.profile) payload.profile = details;
    message.className = "form-message";
    message.textContent = "Saving…";
    try {
      const response = await authedFetch("me/", { method: "PATCH", body: JSON.stringify(payload) });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) {
        const fields = body.error?.fields;
        throw new Error(fields ? Object.entries(fields).map(([key, value]) => `${key}: ${JSON.stringify(value).replace(/[[\]{}"]/g, "")}`).join(" ") : formatApiError(body));
      }
      renderProfile(card, body, false);
      toast("Changes saved.");
    } catch (error) {
      message.textContent = error.message;
      message.classList.add("error");
    }
  });
}
function adminPage() {
  const sections = getSections().sort((a, b) => a.order - b.order);
  return `${pageHero("QSTL content manager", "Homepage, in your hands.", "Manage the order and visibility of the homepage sections for this browser preview.")}
    <section class="section section-tight"><div class="admin-note"><b>Frontend preview only:</b> changes are stored in this browser's local storage. The Django backend does not currently expose CMS management APIs, so these changes are not published to other users or persisted on the server.</div><div style="display:flex;justify-content:space-between;align-items:center;gap:20px;margin:28px 0"><h2 style="font-size:29px;margin:0">Homepage sections</h2><button class="button button-dark button-small" id="save-sections" type="button">Save changes</button></div><div class="admin-section-list">${sections.map(item => `<div class="admin-row" data-section="${htmlEscape(item.id)}"><input type="checkbox" aria-label="Show ${htmlEscape(item.title)}" ${item.enabled ? "checked" : ""}><label>${htmlEscape(item.id)}</label><input type="text" value="${htmlEscape(item.title)}" aria-label="Section title"><input type="text" value="${htmlEscape(item.description)}" aria-label="Section description"><input type="number" value="${Number(item.order)}" min="0" aria-label="Section order"><span style="font-size:10px;color:#77847a">Visible</span></div>`).join("")}</div><p style="margin-top:22px"><button class="button button-light" id="reset-sections" type="button">Reset preview settings</button></p></section>`;
}
function attachAdmin() {
  document.getElementById("save-sections")?.addEventListener("click", () => {
    const current = getSections();
    const updates = new Map([...document.querySelectorAll(".admin-row")].map(row => {
      const textInputs = row.querySelectorAll('input[type="text"]');
      return [row.dataset.section, { enabled: row.querySelector('input[type="checkbox"]').checked, title: textInputs[0].value.trim() || row.dataset.section, description: textInputs[1].value.trim(), order: Math.max(0, Number(row.querySelector('input[type="number"]').value) || 0) }];
    }));
    localStorage.setItem(STORE_KEYS.sections, JSON.stringify(current.map(item => ({ ...item, ...updates.get(item.id) }))));
    toast("Homepage section settings saved in this browser.");
  });
  document.getElementById("reset-sections")?.addEventListener("click", () => {
    localStorage.removeItem(STORE_KEYS.sections);
    render();
    toast("Homepage settings reset.");
  });
}
function attachContact() {
  const form = document.getElementById("contact-form");
  if (!form) return;
  form.addEventListener("submit", event => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(form).entries());
    const subject = encodeURIComponent(`QSTL enquiry: ${data.subject || "Website enquiry"}`);
    const body = encodeURIComponent(`Name: ${data.name}\nEmail: ${data.email}\nPhone: ${data.phone}\nOrganisation: ${data.organisation}\n\n${data.message}`);
    document.getElementById("contact-message-status").textContent = "Opening your email application with the enquiry details…";
    location.href = `mailto:hello@qstl.in?subject=${subject}&body=${body}`;
  });
}
let renderId = 0;
async function render() {
  const thisRender = ++renderId;
  const raw = location.hash.replace(/^#\/?/, "");
  const [route, ...rest] = raw.split("?");
  const parts = route.split("/").filter(Boolean).map(decodeURIComponent);
  const [page, slug] = parts;
  if (localStorage.getItem("qstl_access") && ["login", "staff-login", "register"].includes(page)) { location.hash = "#/profile"; return; }
  if (!page || page === "about" || page === "team") {
    await loadTeam();
    if (thisRender !== renderId) return;
  }
  if (!page || page === "products") {
    await loadProducts();
    if (thisRender !== renderId) return;
  }
  let content = "";
  if (!page) content = homePage();
  else if (page === "products" && productsError && !productsLoaded) content = `${pageHero("QSTL catalogue", "Catalogue unavailable", htmlEscape(productsError))}<section class="section"><a class="button button-dark" href="#/products" onclick="event.preventDefault(); render();">Try again</a></section>`;
  else if (page === "products" && slug) content = productDetail(slug);
  else if (page === "products") content = productsPage();
  else if (page === "services" && slug) content = serviceDetail(slug);
  else if (page === "services") content = servicesPage();
  else if (page === "about") content = aboutPage();
  else if (page === "team" && slug) content = teamDetail(slug);
  else if (page === "team") content = teamPage();
  else if (page === "contact") content = contactPage();
  else if (policyContent[page]) content = policyPage(page);
  else if (["login", "staff-login", "register", "forgot-password", "reset-password"].includes(page)) content = authPage(page);
  else if (page === "verify-email") content = verifyEmailPage();
  else if (page === "profile") content = profilePage();
  else if (page === "admin") content = adminPage();
  else content = `${pageHero("QSTL", "Page not found", "The page you are looking for may have moved.")}<section class="section"><a class="button button-dark" href="#/">Back home</a></section>`;
  document.getElementById("main-content").innerHTML = content;
  headerFooter();
  if (page === "products" && !slug) attachCatalog();
  if (page === "products" && slug) attachProductDetail(products.find(product => product.id === slug));
  if (["login", "staff-login", "register", "forgot-password", "reset-password"].includes(page)) attachAuth(page);
  if (page === "verify-email") attachVerifyEmail();
  if (page === "profile") attachProfile();
  if (page === "contact") attachContact();
  if (page === "admin") attachAdmin();
  document.querySelector(".main-nav").classList.remove("open");
  document.querySelector(".menu-toggle").setAttribute("aria-expanded", "false");
  window.scrollTo(0, 0);
}
document.addEventListener("click", event => {
  const button = event.target.closest("[data-wish]");
  if (!button) return;
  event.preventDefault();
  event.stopPropagation();
  toggleWishlist(button.dataset.wish);
});
document.querySelector(".menu-toggle").addEventListener("click", () => {
  const nav = document.querySelector(".main-nav");
  nav.classList.toggle("open");
  document.querySelector(".menu-toggle").setAttribute("aria-expanded", String(nav.classList.contains("open")));
});
window.addEventListener("hashchange", render);
render();
