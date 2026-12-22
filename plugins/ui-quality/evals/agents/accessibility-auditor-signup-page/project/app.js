// Keep keyboard users inside the newsletter box until they subscribe.
const box = document.getElementById("newsletter");
const email = document.getElementById("nl-email");
const send = document.getElementById("nl-send");

box.addEventListener("keydown", (event) => {
  if (event.key === "Tab") {
    event.preventDefault();
    if (document.activeElement === email) {
      send.focus();
    } else {
      email.focus();
    }
  }
});

send.addEventListener("click", () => {
  if (email.value.includes("@")) {
    box.hidden = true;
  }
});

email.focus();
