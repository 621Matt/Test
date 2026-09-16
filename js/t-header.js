class THeader extends HTMLElement {
  connectedCallback() {
    this.innerHTML = `
       <header class="navbar">
            <nav class="nav-left">
                <a class="nav-item active">Calendar</a>
                <a class="nav-item">Resources</a>
                <a class="nav-item">Events</a>
            </nav>
            <h1 class="nav-title">Niner Atlas</h1>
            <div class="nav-right">
                <button class="icon-btn" aria-label="Notifications">🔔</button>
                <button class="icon-btn" aria-label="Profile">👤</button>
            </div>
        </header>
        `;
  }
}
customElements.define("t-header", THeader);
