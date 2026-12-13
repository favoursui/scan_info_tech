const serviceDefaults = [
  {
    matches: /^(network cabling|structured cabling|ethernet cabling)$/i,
    photo: "cabling",
    description: "Get wired connections installed, labelled and tested for every desk in your office.",
  },
  {
    matches: /^(business wi-fi|wi-fi installation|enterprise wireless network design and installation)$/i,
    photo: "wireless",
    description: "Eliminate dead zones with a site survey and access points installed where you need them.",
  },
  {
    matches: /^fib(re|er) optic splicing$/i,
    photo: "fibre",
    description: "Connect new fibre lines or repair damaged links, with signal testing after every splice.",
  },
  {
    matches: /^(it support|help desk)$/i,
    photo: "support",
    description: "Get help with computers, email and network issues, remotely or at your office.",
  },
];

function serviceCard(service) {
  const defaults = serviceDefaults.find((item) => item.matches.test(service.name));
  const card = document.createElement("article");
  card.className = "service-card";
  card.innerHTML = `
    <div class="service-photo ${defaults?.photo || "support"}"></div>
    <div class="service-info">
      <h3></h3>
      <p></p>
      <button type="button" data-book-service>Request a quote <span aria-hidden="true">→</span></button>
    </div>`;
  if (service.image_url) {
    const image = new Image();
    image.alt = "";
    image.loading = "lazy";
    image.onerror = () => image.remove();
    image.src = service.image_url;
    card.querySelector(".service-photo").append(image);
  }
  card.querySelector("h3").textContent = service.name;
  card.querySelector("p").textContent = service.description || defaults?.description ||
    "Tell us about your project to get a tailored estimate and timeline.";
  const button = card.querySelector("button");
  button.setAttribute("aria-label", `Request a quote for ${service.name}`);
  button.addEventListener("click", () => requestQuote(service.name));
  return card;
}

async function loadServices() {
  const preview = document.getElementById("services-preview-section");
  const grid = document.querySelector(".service-grid");
  try {
    const services = await api.get(preview ? "/services?limit=4" : "/services");
    if (!services.length) {
      if (preview) preview.hidden = true;
      grid.textContent = "No services available yet.";
      return;
    }
    grid.replaceChildren(...services.map(serviceCard));
  } catch {
    grid.textContent = "Could not load services. ";
    const retry = document.createElement("button");
    retry.textContent = "Try again";
    retry.className = "underline";
    retry.onclick = loadServices;
    grid.append(retry);
  }
}

function requestQuote(serviceName) {
  const dialog = document.createElement("dialog");
  dialog.className = "quote-dialog";
  dialog.setAttribute("aria-labelledby", "quote-heading");
  dialog.innerHTML = `
    <button class="quote-close" type="button" aria-label="Close">×</button>
    <h2 id="quote-heading">Request a quote</h2>
    <p class="quote-service"></p>
    <form>
      <label>Full name<input name="client_name" autocomplete="name" maxlength="255" required></label>
      <label>Email address<input name="client_email" type="email" autocomplete="email" required></label>
      <label>Phone number (optional)<input name="client_phone" type="tel" autocomplete="tel" maxlength="50"></label>
      <label>Project details (optional)<textarea name="message" rows="3" maxlength="2000"></textarea></label>
      <button type="submit">Send quote request</button>
    </form>
    <p role="status"></p>`;
  dialog.querySelector(".quote-service").textContent = serviceName;
  dialog.querySelector(".quote-close").onclick = () => dialog.close();
  dialog.onclose = () => dialog.remove();
  const form = dialog.querySelector("form");
  const message = dialog.querySelector('[role="status"]');
  form.onsubmit = async (event) => {
    event.preventDefault();
    const submit = form.querySelector("button");
    const payload = Object.fromEntries(new FormData(form));
    payload.client_name = payload.client_name.trim();
    if (!payload.client_name) {
      message.textContent = "Enter your full name.";
      return;
    }
    submit.disabled = true;
    submit.textContent = "Sending…";
    message.textContent = "";
    try {
      const result = await api.post("/services/book", { ...payload, service_name: serviceName });
      form.remove();
      message.textContent = result.detail;
      dialog.querySelector(".quote-close").focus();
    } catch (error) {
      message.textContent = typeof error.detail === "string" ? error.detail :
        "Please check your details and try again.";
      submit.disabled = false;
      submit.textContent = "Send quote request";
    }
  };
  document.body.append(dialog);
  dialog.showModal();
}

loadServices();
