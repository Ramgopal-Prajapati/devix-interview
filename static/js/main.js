// DeviX Platform - Core Client Utilities

document.addEventListener('DOMContentLoaded', () => {
  // Mobile Navigation Menu Toggle
  const toggleBtn = document.getElementById('mobileNavToggle');
  const navDrawer = document.getElementById('primaryNavMenu');

  if (toggleBtn && navDrawer) {
    toggleBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      const isOpen = navDrawer.classList.toggle('mobile-open');
      toggleBtn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
      toggleBtn.innerHTML = isOpen
        ? '<i class="fa-solid fa-xmark"></i>'
        : '<i class="fa-solid fa-bars"></i>';
    });

    document.addEventListener('click', (e) => {
      if (navDrawer.classList.contains('mobile-open') && !navDrawer.contains(e.target) && !toggleBtn.contains(e.target)) {
        navDrawer.classList.remove('mobile-open');
        toggleBtn.setAttribute('aria-expanded', 'false');
        toggleBtn.innerHTML = '<i class="fa-solid fa-bars"></i>';
      }
    });
  }

  // Auto-dismiss alerts after 6 seconds
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(alert => {
    setTimeout(() => {
      alert.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
      alert.style.opacity = '0';
      alert.style.transform = 'translateY(-10px)';
      setTimeout(() => alert.remove(), 500);
    }, 6000);
  });
});
