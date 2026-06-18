// Auto-dismiss flash messages after 5 seconds
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".flash").forEach(flash => {
    setTimeout(() => {
      flash.style.transition = "opacity .4s ease, transform .4s ease";
      flash.style.opacity = "0";
      flash.style.transform = "translateY(-6px)";
      setTimeout(() => flash.remove(), 400);
    }, 5000);
  });
});
