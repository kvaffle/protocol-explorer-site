const search = document.querySelector(".search");
const filter = document.querySelector("#filter");
const status = document.querySelector("#status");
const sections = [...document.querySelectorAll("[data-section]")].map((section) => ({
  section,
  description: section.querySelector("h3").textContent + " " + section.querySelector("p").textContent,
  topics: [...section.querySelectorAll("li")],
}));

const normalize = (value) => value.toLocaleLowerCase("ru").replaceAll("ё", "е").trim();

function updateCatalog() {
  const query = normalize(filter.value);
  let count = 0;
  for (const { section, description, topics } of sections) {
    const matchesSection = normalize(description).includes(query);
    let shown = 0;
    for (const topic of topics) {
      topic.hidden = !matchesSection && !normalize(topic.textContent).includes(query);
      if (!topic.hidden) shown += 1;
    }
    section.hidden = shown === 0;
    count += shown;
  }
  status.hidden = !query;
  status.textContent = count ? `Найдено тем: ${count}` : "По этому запросу ничего не найдено.";
}

search.hidden = false;
filter.addEventListener("input", updateCatalog);
updateCatalog();
