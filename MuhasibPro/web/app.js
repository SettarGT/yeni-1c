// AGA Mühasibat — Frontend Tətbiqi
// Azərbaycan qanunvericiliyinə uyğun sadə uçot proqramı.

// --- Bütün /api/ sorğularına avtomatik `company` parametri əlavə edilir ---
const _origFetch = window.fetch.bind(window);
window.fetch = function (url, opts) {
    if (typeof url === "string" && url.indexOf("/api/") !== -1 &&
        url.indexOf("/api/login") === -1 &&
        url.indexOf("/api/companies") === -1 &&
        url.indexOf("/api/info") === -1) {
        const cid = App.currentCompanyId;
        if (cid) {
            url = url + (url.indexOf("?") === -1 ? "?" : "&") + "company=" + cid;
        }
    }
    return _origFetch(url, opts);
};

const App = {
    metadata: null,
    currentSubsystem: "Dashboard",
    currentView: { type: "dashboard", name: null },
    currentCompanyId: null,
    currentCompanyName: "",
    cache: {
        products: [],
        counterparties: [],
        warehouses: [],
        priceTypes: [],
        currencies: [],
        units: [],
        vatRates: [],
        cashAccounts: [],
        bankAccounts: []
    },
    activeDoc: null,

    async init() {
        this.setupNavigation();
        this.setupLogin();
        await this.showSplash();
        // Yüklənmə animasiyasından sonra login ekranına keçid
        const authed = sessionStorage.getItem("aga_auth") === "1";
        if (authed) {
            this.showCompanySelect();
        } else {
            this.showScreen("login");
        }
    },

    // ============ EKRAN KEÇİDLƏRİ ============
    showScreen(name) {
        ["splash", "login", "companySelect", "app"].forEach(id => {
            const el = document.getElementById(id);
            if (el) el.style.display = (id === name) ? "flex" : "none";
        });
    },

    async showSplash() {
        this.showScreen("splash");
        const fill = document.getElementById("loaderFill");
        if (!fill) return;
        // Yenidən başlat
        fill.style.transition = "none";
        fill.style.width = "0%";
        void fill.offsetWidth; // reflow
        fill.style.transition = "width 1.6s ease-in-out";
        fill.style.width = "100%";
        await new Promise(res => setTimeout(res, 1700));
    },

    setupLogin() {
        const form = document.getElementById("loginForm");
        if (form) {
            form.addEventListener("submit", (e) => {
                e.preventDefault();
                this.doLogin();
            });
        }
    },

    async doLogin() {
        const username = document.getElementById("loginUsername").value.trim();
        const password = document.getElementById("loginPassword").value;
        const errBox = document.getElementById("loginError");
        errBox.style.display = "none";

        try {
            const res = await _origFetch("/api/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ username, password })
            }).then(r => r.json());
            if (!res.success) {
                errBox.textContent = res.error || "Giriş uğursuz oldu";
                errBox.style.display = "block";
                return;
            }
            sessionStorage.setItem("aga_auth", "1");
            this.showCompanySelect();
        } catch (e) {
            errBox.textContent = "Serverə qoşulmaq mümkün olmadı";
            errBox.style.display = "block";
        }
    },

    logout() {
        sessionStorage.removeItem("aga_auth");
        sessionStorage.removeItem("aga_company");
        this.currentCompanyId = null;
        this.currentCompanyName = "";
        this.showScreen("login");
    },

    switchCompany() {
        this.showCompanySelect();
    },

    // ============ ŞİRKƏT SEÇİMİ ============
    async showCompanySelect() {
        this.showScreen("companySelect");
        const list = document.getElementById("companyList");
        list.innerHTML = `<div style="text-align:center; color:#777;">Yüklənir...</div>`;
        try {
            const res = await _origFetch("/api/companies").then(r => r.json());
            const companies = res.companies || [];
            if (companies.length === 0) {
                list.innerHTML = `<div class="company-empty">Hələ heç bir şirkət yoxdur. Aşağıdan ilk şirkətinizi əlavə edin.</div>`;
            } else {
                list.innerHTML = companies.map(c => `
                    <div class="company-card" onclick="App.enterCompany(${c.id})">
                        <div class="company-card-icon">🏢</div>
                        <div class="company-card-info">
                            <div class="company-card-name">${c.name}</div>
                            <div class="company-card-date">${(c.created_at || "").split(" ")[0]}</div>
                        </div>
                        <div class="company-card-arrow">→</div>
                    </div>
                `).join("");
            }
        } catch (e) {
            list.innerHTML = `<div style="text-align:center; color:#c24a4a;">Şirkət siyahısı yüklənmədi</div>`;
        }
    },

    async createCompany() {
        const inp = document.getElementById("newCompanyName");
        const name = inp.value.trim();
        if (!name) { alert("Şirkətin adını daxil edin!"); return; }
        try {
            const res = await _origFetch("/api/companies", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ name })
            }).then(r => r.json());
            if (!res.success) throw new Error(res.error);
            inp.value = "";
            await this.showCompanySelect();
        } catch (e) {
            alert("Şirkət yaradılarkən xəta: " + e.message);
        }
    },

    async enterCompany(companyId) {
        try {
            const res = await _origFetch("/api/companies").then(r => r.json());
            const comp = (res.companies || []).find(c => c.id === companyId);
            this.currentCompanyId = companyId;
            this.currentCompanyName = comp ? comp.name : "Şirkət";
            sessionStorage.setItem("aga_company", companyId);
            document.getElementById("currentCompanyDisplay").textContent = this.currentCompanyName;

            this.showScreen("app");
            await this.loadCommonCatalogs();
            this.renderSubsystem("Dashboard");
        } catch (e) {
            alert("Şirkət açılarkən xəta: " + e.message);
        }
    },

    setupNavigation() {
        document.querySelectorAll("#subsystemsNav .nav-tab").forEach(tab => {
            tab.addEventListener("click", () => {
                document.querySelectorAll("#subsystemsNav .nav-tab").forEach(t => t.classList.remove("active"));
                tab.classList.add("active");
                const sub = tab.getAttribute("data-subsystem");
                this.renderSubsystem(sub);
            });
        });
    },

    async loadCommonCatalogs() {
        try {
            const [p, cp, wh, pt, c, u, vr, ca, ba] = await Promise.all([
                fetch("/api/catalogs/Products").then(r => r.json()),
                fetch("/api/catalogs/Counterparties").then(r => r.json()),
                fetch("/api/catalogs/Warehouses").then(r => r.json()),
                fetch("/api/catalogs/PriceTypes").then(r => r.json()),
                fetch("/api/catalogs/Currencies").then(r => r.json()),
                fetch("/api/catalogs/Units").then(r => r.json()),
                fetch("/api/catalogs/VATRates").then(r => r.json()),
                fetch("/api/catalogs/CashAccounts").then(r => r.json()),
                fetch("/api/catalogs/BankAccounts").then(r => r.json()),
            ]);
            this.cache.products = p.items || [];
            this.cache.counterparties = cp.items || [];
            this.cache.warehouses = wh.items || [];
            this.cache.priceTypes = pt.items || [];
            this.cache.currencies = c.items || [];
            this.cache.units = u.items || [];
            this.cache.vatRates = vr.items || [];
            this.cache.cashAccounts = ca.items || [];
            this.cache.bankAccounts = ba.items || [];
        } catch (e) {
            console.error("Soraqçalar yüklənərkən xəta:", e);
        }
    },

    renderSubsystem(subName) {
        this.currentSubsystem = subName;
        const cmdBar = document.getElementById("subsystemCommandBar");
        cmdBar.innerHTML = "";

        if (subName === "Dashboard") {
            this.renderDashboard();
            return;
        }
        if (subName === "More") {
            this.renderMoreMenu();
            return;
        }

        const configs = {
            Sales: {
                docs: [
                    { type: "SalesInvoice", label: "Satış qaimələri (Sales invoices)", icon: "📄" }
                ],
                cats: [
                    { type: "Counterparties", label: "Müştərilər (Customers)", icon: "👥", filter: { customer: 1 } },
                    { type: "Products", label: "Mallar və xidmətlər (Products)", icon: "🏷️" },
                    { type: "PriceTypes", label: "Qiymət növləri (Price types)", icon: "💲" }
                ],
                reps: [
                    { type: "Sales", label: "Satış hesabatı", icon: "📊" },
                    { type: "ProfitOnSales", label: "Satışdan mənfəət", icon: "💰" },
                    { type: "CustomerBalance", label: "Müştəri borcları", icon: "📑" },
                    { type: "PriceList", label: "Qiymət siyahısı", icon: "📋" }
                ]
            },
            Purchases: {
                docs: [
                    { type: "SupplierInvoice", label: "Alış qaimələri (Supplier invoices)", icon: "📄" }
                ],
                cats: [
                    { type: "Counterparties", label: "Təchizatçılar (Suppliers)", icon: "🏢", filter: { supplier: 1 } },
                    { type: "Products", label: "Mallar və xidmətlər", icon: "🏷️" }
                ],
                reps: [
                    { type: "Purchases", label: "Alış hesabatı", icon: "📊" },
                    { type: "SupplierBalance", label: "Təchizatçı borcları", icon: "📑" },
                    { type: "PriceList", label: "Qiymət siyahısı", icon: "📋" }
                ]
            },
            Warehouses: {
                docs: [
                    { type: "InventoryTransfer", label: "Yerdəyişmə (Transfer)", icon: "🔄" },
                    { type: "InventoryIncrease", label: "Mədaxil (Increase)", icon: "📥" },
                    { type: "InventoryWriteOff", label: "Silinmə (Write-off)", icon: "📤" }
                ],
                cats: [
                    { type: "Warehouses", label: "Anbarlar (Warehouses)", icon: "🏭" },
                    { type: "Products", label: "Mallar və xidmətlər", icon: "🏷️" }
                ],
                reps: [
                    { type: "StockStatement", label: "Anbar dövriyyəsi (Stock statement)", icon: "📦" },
                    { type: "AvailableStock", label: "Mövcud qalıqlar (Available stock)", icon: "📋" }
                ]
            },
            CashManagement: {
                docs: [
                    { type: "CashReceipt", label: "Kassa mədaxil (Cash receipt)", icon: "💵" },
                    { type: "CashVoucher", label: "Kassa məxaric (Cash voucher)", icon: "💸" },
                    { type: "BankReceipt", label: "Bank mədaxil (Bank receipt)", icon: "🏦" },
                    { type: "BankPayment", label: "Bank məxaric (Bank payment)", icon: "💳" }
                ],
                cats: [
                    { type: "CashAccounts", label: "Kassalar (Cash-in-hand)", icon: "👛" },
                    { type: "BankAccounts", label: "Bank hesabları (Bank accounts)", icon: "🏛️" },
                    { type: "Currencies", label: "Valyutalar (Currencies)", icon: "💱" }
                ],
                reps: [
                    { type: "CashStatement", label: "Kassa və bank hesabatı", icon: "📊" }
                ]
            },
            Company: {
                cats: [
                    { type: "Companies", label: "Təşkilatlar (Companies)", icon: "🏢" },
                    { type: "Currencies", label: "Valyutalar", icon: "💱" },
                    { type: "VATRates", label: "ƏDV dərəcələri (VAT rates)", icon: "📐" },
                    { type: "TaxExemptionReasons", label: "Vergidən azadolma səbəbləri", icon: "📜" },
                    { type: "VATWithholdingCodes", label: "ƏDV tutulma kodları", icon: "🔢" }
                ],
                reps: []
            },
            Reports: {
                reps: [
                    { type: "Sales", label: "Satış hesabatı", icon: "💼" },
                    { type: "Purchases", label: "Alış hesabatı", icon: "🛒" },
                    { type: "ProfitOnSales", label: "Satışdan mənfəət", icon: "💰" },
                    { type: "CustomerBalance", label: "Müştəri borcları", icon: "👥" },
                    { type: "SupplierBalance", label: "Təchizatçı borcları", icon: "🏢" },
                    { type: "StockStatement", label: "Anbar dövriyyəsi", icon: "📦" },
                    { type: "AvailableStock", label: "Mövcud qalıqlar", icon: "📋" },
                    { type: "CashStatement", label: "Kassa və bank hesabatı", icon: "💵" },
                    { type: "PriceList", label: "Qiymət siyahısı", icon: "💲" }
                ]
            },
            Administration: {
                docs: [
                    { type: "PricesSetupAuxiliary", label: "Qiymətlərin təyini (Prices setup)", icon: "💲" }
                ],
                cats: [
                    { type: "Users", label: "İstifadəçilər (Users)", icon: "👤" }
                ],
                reps: []
            },
            Accounting: {
                docs: [],
                cats: [],
                reps: [
                    { type: "TrialBalance", label: "Dönmə balansı", icon: "⚖️", accounting: true },
                    { type: "BalanceSheet", label: "Balans (aktiv/öhdəlik/kapital)", icon: "📊", accounting: true },
                    { type: "IncomeStatement", label: "Mənfəət və Zərər", icon: "💰", accounting: true },
                    { type: "GeneralLedger", label: "Baş kitab (hesab üzrə)", icon: "📖", accounting: true },
                    { type: "Journal", label: "Yevmiyyə qeydləri", icon: "📝", accounting: true }
                ]
            }
        };

        const cfg = configs[subName] || {};

        // Sənədlər qrupu
        if (cfg.docs && cfg.docs.length > 0) {
            const grp = document.createElement("div");
            grp.className = "cmd-group";
            grp.innerHTML = `<span class="cmd-group-label">Sənədlər:</span>`;
            cfg.docs.forEach(d => {
                const btn = document.createElement("button");
                btn.className = "cmd-btn";
                btn.innerHTML = `${d.icon} ${d.label}`;
                btn.onclick = () => this.showDocumentJournal(d.type, d.label);
                grp.appendChild(btn);
            });
            cmdBar.appendChild(grp);
        }

        // Soraqçalar qrupu
        if (cfg.cats && cfg.cats.length > 0) {
            const grp = document.createElement("div");
            grp.className = "cmd-group";
            grp.innerHTML = `<span class="cmd-group-label">Soraqçalar:</span>`;
            cfg.cats.forEach(c => {
                const btn = document.createElement("button");
                btn.className = "cmd-btn";
                btn.innerHTML = `${c.icon} ${c.label}`;
                btn.onclick = () => this.showCatalogList(c.type, c.label, c.filter);
                grp.appendChild(btn);
            });
            cmdBar.appendChild(grp);
        }

        // Hesabatlar qrupu
        if (cfg.reps && cfg.reps.length > 0) {
            const grp = document.createElement("div");
            grp.className = "cmd-group";
            grp.innerHTML = `<span class="cmd-group-label">Hesabatlar:</span>`;
            cfg.reps.forEach(r => {
                const btn = document.createElement("button");
                btn.className = "cmd-btn";
                btn.innerHTML = `${r.icon} ${r.label}`;
                btn.onclick = () => this.openRep(r);
                grp.appendChild(btn);
            });
            cmdBar.appendChild(grp);
        }

        // İlkin açılış görünüşü
        if (cfg.docs && cfg.docs.length > 0) {
            this.showDocumentJournal(cfg.docs[0].type, cfg.docs[0].label);
        } else if (cfg.cats && cfg.cats.length > 0) {
            this.showCatalogList(cfg.cats[0].type, cfg.cats[0].label, cfg.cats[0].filter);
        } else if (cfg.reps && cfg.reps.length > 0) {
            this.openRep(cfg.reps[0]);
        }
    },

    openRep(r) {
        if (r.accounting) {
            this.showAccounting(r.type, r.label);
        } else {
            this.showReport(r.type, r.label);
        }
    },

    renderMoreMenu() {
        this.currentView = { type: "more", name: "More" };
        const ws = document.getElementById("workspace");
        ws.innerHTML = `
            <div class="view-container">
                <div class="view-header">
                    <div class="view-title">⚙️ Ətraflı bölmələr</div>
                </div>
                <div class="aga-tiles">
                    <div class="aga-tile" onclick="App.renderSubsystem('Company')">
                        <div class="tile-icon">🏢</div>
                        <div class="tile-label">Şirkət</div>
                        <div class="tile-desc">Təşkilat, valyuta, ƏDV dərəcələri</div>
                    </div>
                    <div class="aga-tile" onclick="App.renderSubsystem('Administration')">
                        <div class="tile-icon">🛠️</div>
                        <div class="tile-label">İdarəetmə</div>
                        <div class="tile-desc">Qiymət təyini, istifadəçilər</div>
                    </div>
                    <div class="aga-tile" onclick="App.showCatalogList('Companies', 'Təşkilatlar')">
                        <div class="tile-icon">🏢</div>
                        <div class="tile-label">Təşkilatlar</div>
                        <div class="tile-desc">Şirkət kartları</div>
                    </div>
                    <div class="aga-tile" onclick="App.showCatalogList('Currencies', 'Valyutalar')">
                        <div class="tile-icon">💱</div>
                        <div class="tile-label">Valyutalar</div>
                        <div class="tile-desc">Məzənnə və valyuta siyahısı</div>
                    </div>
                    <div class="aga-tile" onclick="App.showCatalogList('VATRates', 'ƏDV dərəcələri')">
                        <div class="tile-icon">📐</div>
                        <div class="tile-label">ƏDV dərəcələri</div>
                        <div class="tile-desc">Vergi dərəcə parametrləri</div>
                    </div>
                    <div class="aga-tile" onclick="App.showCatalogList('Users', 'İstifadəçilər')">
                        <div class="tile-icon">👤</div>
                        <div class="tile-label">İstifadəçilər</div>
                        <div class="tile-desc">Hesablar və rollar</div>
                    </div>
                </div>
            </div>
        `;
    },

    // ====================================================================
    // DASHBOARD GÖRÜNÜŞÜ
    // ====================================================================
    async renderDashboard() {
        const ws = document.getElementById("workspace");
        ws.innerHTML = `<div style="padding:20px; text-align:center;">Məlumatlar yüklənir...</div>`;

        try {
            const res = await fetch("/api/dashboard").then(r => r.json());
            if (!res.success) throw new Error(res.error);
            const d = res.data;
            const m = d.metrics;

            ws.innerHTML = `
                <div class="aga-tiles">
                    <div class="aga-tile" onclick="App.renderSubsystem('Sales')">
                        <div class="tile-icon">💼</div>
                        <div class="tile-label">Satış</div>
                        <div class="tile-desc">Qaimə və müştəri borcları</div>
                    </div>
                    <div class="aga-tile" onclick="App.renderSubsystem('Purchases')">
                        <div class="tile-icon">🛒</div>
                        <div class="tile-label">Alış</div>
                        <div class="tile-desc">Təchizatçı qaimələri</div>
                    </div>
                    <div class="aga-tile" onclick="App.renderSubsystem('CashManagement')">
                        <div class="tile-icon">💵</div>
                        <div class="tile-label">Kassa &amp; Bank</div>
                        <div class="tile-desc">Ödəniş və mədaxillər</div>
                    </div>
                    <div class="aga-tile" onclick="App.renderSubsystem('Warehouses')">
                        <div class="tile-icon">📦</div>
                        <div class="tile-label">Anbar</div>
                        <div class="tile-desc">Qalıq və yerdəyişmə</div>
                    </div>
                    <div class="aga-tile" onclick="App.renderSubsystem('Accounting')">
                        <div class="tile-icon">📒</div>
                        <div class="tile-label">Mühasibat</div>
                        <div class="tile-desc">Balans, yevmiyyə, baş kitab</div>
                    </div>
                    <div class="aga-tile" onclick="App.renderSubsystem('Reports')">
                        <div class="tile-icon">📈</div>
                        <div class="tile-label">Hesabatlar</div>
                        <div class="tile-desc">Satış, alış, anbar hesabatları</div>
                    </div>
                </div>

                <div class="dashboard-metrics">
                    <div class="metric-card primary">
                        <div class="title">Bugünkü Satışlar</div>
                        <div class="value">${m.today_sales.toFixed(2)}<span class="unit">AZN</span></div>
                    </div>
                    <div class="metric-card success">
                        <div class="title">Aylıq Satış Dövriyyəsi</div>
                        <div class="value">${m.month_sales.toFixed(2)}<span class="unit">AZN</span></div>
                    </div>
                    <div class="metric-card warning">
                        <div class="title">Aylıq Ümumi Mənfəət</div>
                        <div class="value">${m.month_profit.toFixed(2)}<span class="unit">AZN</span></div>
                    </div>
                    <div class="metric-card">
                        <div class="title">Kassa və Bank Qalıqları</div>
                        <div class="value">${m.total_liquid_funds.toFixed(2)}<span class="unit">AZN</span></div>
                        <div style="font-size:11px; color:#777; margin-top:4px;">Kassa: ${m.cash_balance.toFixed(2)} | Bank: ${m.bank_balance.toFixed(2)}</div>
                    </div>
                    <div class="metric-card danger">
                        <div class="title">Müştəri Borcları (Debitor)</div>
                        <div class="value">${m.customer_debt.toFixed(2)}<span class="unit">AZN</span></div>
                    </div>
                    <div class="metric-card">
                        <div class="title">Təchizatçı Borcları (Kreditor)</div>
                        <div class="value">${m.supplier_debt.toFixed(2)}<span class="unit">AZN</span></div>
                    </div>
                    <div class="metric-card">
                        <div class="title">Anbar Qalıq Dəyəri</div>
                        <div class="value">${m.inventory_value.toFixed(2)}<span class="unit">AZN</span></div>
                    </div>
                </div>

                <div class="dashboard-sections">
                    <div class="dash-box">
                        <div class="dash-box-header">
                            <span>Top Satılan Məhsullar</span>
                            <span style="font-size:11px; font-weight:normal; color:#888;">Gəlirə görə</span>
                        </div>
                        <div class="dash-box-body">
                            <table class="onec-table">
                                <thead>
                                    <tr>
                                        <th>Məhsul</th>
                                        <th style="text-align:right;">Miqdar</th>
                                        <th style="text-align:right;">Məbləğ (AZN)</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    ${d.top_products.map(p => `
                                        <tr>
                                            <td><strong>${p.product_name}</strong></td>
                                            <td class="num-cell">${p.total_qty.toFixed(2)}</td>
                                            <td class="num-cell">${p.total_amt.toFixed(2)}</td>
                                        </tr>
                                    `).join("") || '<tr><td colspan="3" style="text-align:center;">Satış qeydi yoxdur</td></tr>'}
                                </tbody>
                            </table>
                        </div>
                    </div>

                    <div class="dash-box">
                        <div class="dash-box-header">
                            <span>Son Əməliyyat Sənədləri</span>
                            <span style="font-size:11px; font-weight:normal; color:#888;">Son 8 sənəd</span>
                        </div>
                        <div class="dash-box-body">
                            <table class="onec-table">
                                <thead>
                                    <tr>
                                        <th style="width:25px;">Status</th>
                                        <th>Sənəd №</th>
                                        <th>Tarix</th>
                                        <th style="text-align:right;">Məbləğ</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    ${d.recent_docs.map(doc => `
                                        <tr onclick="App.openDocument('${doc.doc_type}', ${doc.id})">
                                            <td style="text-align:center;">
                                                ${doc.posted ? '<span class="status-badge status-posted">✔️</span>' : '<span class="status-badge status-draft">⚪</span>'}
                                            </td>
                                            <td><strong>${doc.doc_title} ${doc.number}</strong></td>
                                            <td>${doc.date.split(" ")[0]}</td>
                                            <td class="num-cell">${doc.total ? doc.total.toFixed(2) : "—"}</td>
                                        </tr>
                                    `).join("") || '<tr><td colspan="4" style="text-align:center;">Sənəd tapılmadı</td></tr>'}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            `;
        } catch (e) {
            ws.innerHTML = `<div style="color:red; padding:20px;">Dashboard yüklənmə xətası: ${e.message}</div>`;
        }
    },

    // ====================================================================
    // SƏNƏD JURNALI GÖRÜNÜŞÜ (DOCUMENT JOURNAL)
    // ====================================================================
    async showDocumentJournal(docType, title) {
        this.currentView = { type: "documents", name: docType, title };
        const ws = document.getElementById("workspace");

        ws.innerHTML = `
            <div class="view-container">
                <div class="view-header">
                    <div class="view-title">📄 ${title}</div>
                    <div class="view-actions">
                        <button class="btn btn-primary" onclick="App.createNewDocument('${docType}')">➕ Yeni sənəd</button>
                        <button class="btn btn-secondary" onclick="App.refreshCurrentView()">🔄 Yenilə</button>
                    </div>
                </div>
                <div class="view-filter-bar">
                    <div class="filter-item">
                        <label>Tarixdən:</label>
                        <input type="date" id="journalFilterDateFrom" class="form-control" onchange="App.applyJournalFilters()">
                    </div>
                    <div class="filter-item">
                        <label>Tarixədək:</label>
                        <input type="date" id="journalFilterDateTo" class="form-control" onchange="App.applyJournalFilters()">
                    </div>
                    <div class="filter-item">
                        <label>Axtarış:</label>
                        <input type="text" id="journalFilterSearch" class="form-control" placeholder="Nömrə və ya qeyd..." oninput="App.applyJournalFilters()">
                    </div>
                </div>
                <div class="table-responsive" id="journalTableContainer">
                    <div style="padding:20px; text-align:center;">Sənədlər yüklənir...</div>
                </div>
            </div>
        `;

        await this.loadJournalData(docType);
    },

    async loadJournalData(docType, filters = {}) {
        const container = document.getElementById("journalTableContainer");
        if (!container) return;

        try {
            const qs = new URLSearchParams(filters).toString();
            const res = await fetch(`/api/documents/${docType}?${qs}`).then(r => r.json());
            if (!res.success) throw new Error(res.error);
            const docs = res.documents || [];

            let cols = ["Status", "Nömrə", "Tarix", "Əsas Tərəf / Hesab", "Anbar", "Məbləğ (AZN)", "Qeyd"];
            if (docType.startsWith("Cash") || docType.startsWith("Bank")) {
                cols = ["Status", "Nömrə", "Tarix", "Hesab", "Kontragent", "Əməliyyat", "Məbləğ (AZN)", "Qeyd"];
            } else if (docType.startsWith("Inventory")) {
                cols = ["Status", "Nömrə", "Tarix", "Anbar (Göndərən)", "Anbar (Qəbul edən)", "Qeyd"];
            }

            container.innerHTML = `
                <table class="onec-table">
                    <thead>
                        <tr>
                            ${cols.map(c => `<th>${c}</th>`).join("")}
                            <th style="width:140px; text-align:center;">Əməliyyatlar</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${docs.map(d => this.renderJournalRow(docType, d)).join("") || `<tr><td colspan="${cols.length + 1}" style="text-align:center; padding:20px; color:#888;">Heç bir sənəd tapılmadı</td></tr>`}
                    </tbody>
                </table>
            `;
        } catch (e) {
            container.innerHTML = `<div style="color:red; padding:20px;">Sənədlər yüklənərkən xəta: ${e.message}</div>`;
        }
    },

    renderJournalRow(docType, d) {
        const statusHtml = d.posted
            ? '<span class="status-badge status-posted" title="Təsdiqlənib (Posted)">✔️ Təsdiq</span>'
            : '<span class="status-badge status-draft" title="Qaralama (Draft)">⚪ Qaralama</span>';

        let rowCols = "";
        if (docType === "SalesInvoice") {
            rowCols = `
                <td><strong>${d.number}</strong></td>
                <td>${d.date.split(" ")[0]}</td>
                <td>${d.customer_name || "—"}</td>
                <td>${d.warehouse_name || "—"}</td>
                <td class="num-cell"><strong>${d.total ? d.total.toFixed(2) : "0.00"}</strong></td>
                <td>${d.comment || ""}</td>
            `;
        } else if (docType === "SupplierInvoice") {
            rowCols = `
                <td><strong>${d.number}</strong></td>
                <td>${d.date.split(" ")[0]}</td>
                <td>${d.supplier_name || "—"}</td>
                <td>${d.warehouse_name || "—"}</td>
                <td class="num-cell"><strong>${d.total ? d.total.toFixed(2) : "0.00"}</strong></td>
                <td>${d.comment || ""}</td>
            `;
        } else if (docType in { CashReceipt: 1, CashVoucher: 1 }) {
            rowCols = `
                <td><strong>${d.number}</strong></td>
                <td>${d.date.split(" ")[0]}</td>
                <td>${d.cash_account_name || "Kassa"}</td>
                <td>${d.counterparty_name || "—"}</td>
                <td>${d.operation || ""}</td>
                <td class="num-cell"><strong>${d.payment_amount.toFixed(2)}</strong></td>
                <td>${d.comment || ""}</td>
            `;
        } else if (docType in { BankReceipt: 1, BankPayment: 1 }) {
            rowCols = `
                <td><strong>${d.number}</strong></td>
                <td>${d.date.split(" ")[0]}</td>
                <td>${d.bank_account_name || "Bank"}</td>
                <td>${d.counterparty_name || "—"}</td>
                <td>${d.operation || ""}</td>
                <td class="num-cell"><strong>${d.payment_amount.toFixed(2)}</strong></td>
                <td>${d.comment || ""}</td>
            `;
        } else if (docType === "InventoryTransfer") {
            rowCols = `
                <td><strong>${d.number}</strong></td>
                <td>${d.date.split(" ")[0]}</td>
                <td>${d.warehouse_name || "—"}</td>
                <td>${d.warehouse_receiver_name || "—"}</td>
                <td>${d.comment || ""}</td>
            `;
        } else {
            rowCols = `
                <td><strong>${d.number}</strong></td>
                <td>${d.date.split(" ")[0]}</td>
                <td>${d.warehouse_name || d.price_type_name || "—"}</td>
                <td>—</td>
                <td>${d.comment || ""}</td>
            `;
        }

        return `
            <tr ondblclick="App.openDocument('${docType}', ${d.id})">
                <td style="text-align:center;">${statusHtml}</td>
                ${rowCols}
                <td style="text-align:center;">
                    <button class="btn btn-secondary" style="padding:2px 6px; font-size:11px;" onclick="App.openDocument('${docType}', ${d.id})" title="Redaktə et">✏️</button>
                    ${d.posted ? `
                        <button class="btn btn-warning" style="padding:2px 6px; font-size:11px;" onclick="App.unpostDocFromJournal('${docType}', ${d.id})" title="Təsdiqi ləğv et">⚪</button>
                        <button class="btn btn-info" style="padding:2px 6px; font-size:11px;" onclick="App.showRecordsModal('${docType}', ${d.id})" title="Hərəkətlər (Records)">📋</button>
                    ` : `
                        <button class="btn btn-success" style="padding:2px 6px; font-size:11px;" onclick="App.postDocFromJournal('${docType}', ${d.id})" title="Təsdiq et">✔️</button>
                    `}
                    <button class="btn btn-secondary" style="padding:2px 6px; font-size:11px;" onclick="App.printDocument('${docType}', ${d.id})" title="Çap et">🖨️</button>
                    <button class="btn btn-danger" style="padding:2px 6px; font-size:11px;" onclick="App.deleteDocFromJournal('${docType}', ${d.id})" title="Sil">❌</button>
                </td>
            </tr>
        `;
    },

    applyJournalFilters() {
        if (this.currentView.type !== "documents") return;
        const filters = {
            date_from: document.getElementById("journalFilterDateFrom")?.value || "",
            date_to: document.getElementById("journalFilterDateTo")?.value || "",
            search: document.getElementById("journalFilterSearch")?.value || ""
        };
        this.loadJournalData(this.currentView.name, filters);
    },

    refreshCurrentView() {
        if (this.currentView.type === "documents") {
            this.applyJournalFilters();
        } else if (this.currentView.type === "catalog") {
            this.showCatalogList(this.currentView.name, this.currentView.title, this.currentView.filter);
        } else if (this.currentView.type === "report") {
            this.generateReport();
        } else if (this.currentView.type === "dashboard") {
            this.renderDashboard();
        } else if (this.currentView.type === "accounting") {
            this.generateAccounting();
        }
    },

    // ====================================================================
    // SƏNƏDİN REDAKTƏ MODALI (DOCUMENT EDITOR)
    // ====================================================================
    async createNewDocument(docType) {
        const today = new Date().toISOString().split("T")[0];
        const newDoc = {
            id: null,
            doc_type: docType,
            number: "",
            date: today + " 12:00:00",
            posted: 0,
            tabular_sections: {
                Inventory: [],
                AdvanceClearing: [],
                PaymentDetails: [],
                ProductPrices: []
            }
        };
        this.openDocModal(newDoc);
    },

    async openDocument(docType, docId) {
        try {
            const res = await fetch(`/api/documents/${docType}/${docId}`).then(r => r.json());
            if (!res.success) throw new Error(res.error);
            this.openDocModal(res.document);
        } catch (e) {
            alert("Sənəd açılarkən xəta: " + e.message);
        }
    },

    openDocModal(doc) {
        this.activeDoc = JSON.parse(JSON.stringify(doc));
        const modal = document.getElementById("docModalBackdrop");
        const title = document.getElementById("docModalTitle");
        const body = document.getElementById("docModalBody");

        title.innerHTML = `📄 ${doc.doc_type} ${doc.number ? '№ ' + doc.number : '(Yeni)'} [${doc.posted ? 'TƏSDİQLƏNİB' : 'QARALAMA'}]`;

        // Toolbar visibility
        document.getElementById("btnUnpostDoc").style.display = doc.posted ? "inline-flex" : "none";
        document.getElementById("btnShowRecords").style.display = doc.posted ? "inline-flex" : "none";

        body.innerHTML = this.buildDocFormHtml(doc);
        this.attachDocFormEvents();

        modal.style.display = "flex";
    },

    closeDocModal() {
        document.getElementById("docModalBackdrop").style.display = "none";
        this.activeDoc = null;
    },

    buildDocFormHtml(doc) {
        const isSales = doc.doc_type === "SalesInvoice";
        const isSupp = doc.doc_type === "SupplierInvoice";
        const isCash = doc.doc_type.startsWith("Cash");
        const isBank = doc.doc_type.startsWith("Bank");
        const isWh = doc.doc_type.startsWith("Inventory");
        const isPriceSetup = doc.doc_type === "PricesSetupAuxiliary";

        let headerFields = `
            <div class="form-group">
                <label>Sənəd Nömrəsi:</label>
                <input type="text" id="doc_number" class="form-control" value="${doc.number || ''}" placeholder="Avtomatik (məs. SI-00000001)">
            </div>
            <div class="form-group">
                <label>Tarix:</label>
                <input type="text" id="doc_date" class="form-control" value="${doc.date || ''}">
            </div>
        `;

        if (isSales) {
            headerFields += `
                <div class="form-group">
                    <label>Müştəri (Customer):</label>
                    <select id="doc_customer_id" class="form-control">
                        <option value="">-- Seçin --</option>
                        ${this.cache.counterparties.filter(c => c.customer).map(c => `
                            <option value="${c.id}" ${doc.customer_id == c.id ? 'selected' : ''}>${c.description} (VÖEN: ${c.tin || '—'})</option>
                        `).join("")}
                    </select>
                </div>
                <div class="form-group">
                    <label>Anbar (Warehouse):</label>
                    <select id="doc_warehouse_id" class="form-control">
                        ${this.cache.warehouses.map(w => `
                            <option value="${w.id}" ${doc.warehouse_id == w.id ? 'selected' : ''}>${w.description}</option>
                        `).join("")}
                    </select>
                </div>
                <div class="form-group">
                    <label>Qiymət Növü:</label>
                    <select id="doc_price_type_id" class="form-control">
                        ${this.cache.priceTypes.map(pt => `
                            <option value="${pt.id}" ${doc.price_type_id == pt.id ? 'selected' : ''}>${pt.description}</option>
                        `).join("")}
                    </select>
                </div>
            `;
        } else if (isSupp) {
            headerFields += `
                <div class="form-group">
                    <label>Təchizatçı (Supplier):</label>
                    <select id="doc_supplier_id" class="form-control">
                        <option value="">-- Seçin --</option>
                        ${this.cache.counterparties.filter(c => c.supplier).map(c => `
                            <option value="${c.id}" ${doc.supplier_id == c.id ? 'selected' : ''}>${c.description} (VÖEN: ${c.tin || '—'})</option>
                        `).join("")}
                    </select>
                </div>
                <div class="form-group">
                    <label>Anbar (Warehouse):</label>
                    <select id="doc_warehouse_id" class="form-control">
                        ${this.cache.warehouses.map(w => `
                            <option value="${w.id}" ${doc.warehouse_id == w.id ? 'selected' : ''}>${w.description}</option>
                        `).join("")}
                    </select>
                </div>
            `;
        } else if (isCash) {
            headerFields += `
                <div class="form-group">
                    <label>Kassa Hesabı (Cash Account):</label>
                    <select id="doc_cash_account_id" class="form-control">
                        ${this.cache.cashAccounts.map(a => `
                            <option value="${a.id}" ${doc.cash_account_id == a.id ? 'selected' : ''}>${a.description}</option>
                        `).join("")}
                    </select>
                </div>
                <div class="form-group">
                    <label>Kontragent:</label>
                    <select id="doc_counterparty_id" class="form-control">
                        <option value="">-- Seçin --</option>
                        ${this.cache.counterparties.map(c => `
                            <option value="${c.id}" ${doc.counterparty_id == c.id ? 'selected' : ''}>${c.description}</option>
                        `).join("")}
                    </select>
                </div>
                <div class="form-group">
                    <label>Ödəniş Məbləği (AZN):</label>
                    <input type="number" step="0.01" id="doc_payment_amount" class="form-control" value="${doc.payment_amount || 0}">
                </div>
            `;
        } else if (isBank) {
            headerFields += `
                <div class="form-group">
                    <label>Bank Hesabı (Bank Account):</label>
                    <select id="doc_bank_account_id" class="form-control">
                        ${this.cache.bankAccounts.map(a => `
                            <option value="${a.id}" ${doc.bank_account_id == a.id ? 'selected' : ''}>${a.description} (${a.iban || ''})</option>
                        `).join("")}
                    </select>
                </div>
                <div class="form-group">
                    <label>Kontragent:</label>
                    <select id="doc_counterparty_id" class="form-control">
                        <option value="">-- Seçin --</option>
                        ${this.cache.counterparties.map(c => `
                            <option value="${c.id}" ${doc.counterparty_id == c.id ? 'selected' : ''}>${c.description}</option>
                        `).join("")}
                    </select>
                </div>
                <div class="form-group">
                    <label>Ödəniş Məbləği (AZN):</label>
                    <input type="number" step="0.01" id="doc_payment_amount" class="form-control" value="${doc.payment_amount || 0}">
                </div>
            `;
        } else if (isWh) {
            headerFields += `
                <div class="form-group">
                    <label>Anbar (Warehouse):</label>
                    <select id="doc_warehouse_id" class="form-control">
                        ${this.cache.warehouses.map(w => `
                            <option value="${w.id}" ${doc.warehouse_id == w.id ? 'selected' : ''}>${w.description}</option>
                        `).join("")}
                    </select>
                </div>
            `;
            if (doc.doc_type === "InventoryTransfer") {
                headerFields += `
                    <div class="form-group">
                        <label>Qəbul Edən Anbar (Receiver):</label>
                        <select id="doc_warehouse_receiver_id" class="form-control">
                            ${this.cache.warehouses.map(w => `
                                <option value="${w.id}" ${doc.warehouse_receiver_id == w.id ? 'selected' : ''}>${w.description}</option>
                            `).join("")}
                        </select>
                    </div>
                `;
            }
        } else if (isPriceSetup) {
            headerFields += `
                <div class="form-group">
                    <label>Qiymət Növü:</label>
                    <select id="doc_price_type_id" class="form-control">
                        ${this.cache.priceTypes.map(pt => `
                            <option value="${pt.id}" ${doc.price_type_id == pt.id ? 'selected' : ''}>${pt.description}</option>
                        `).join("")}
                    </select>
                </div>
            `;
        }

        headerFields += `
            <div class="form-group" style="grid-column: 1 / -1;">
                <label>Qeyd / İzah:</label>
                <input type="text" id="doc_comment" class="form-control" value="${doc.comment || ''}" placeholder="Əlavə qeydlər...">
            </div>
        `;

        // Tabular Section: Inventory
        let tsHtml = "";
        if (isSales || isSupp || isWh) {
            const items = doc.tabular_sections?.Inventory || [];
            tsHtml = `
                <div style="margin-top:16px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                        <strong style="font-size:13px; color:#444;">Mallar və Xidmətlər (Inventory):</strong>
                        <button type="button" class="btn btn-secondary" onclick="App.addDocInventoryRow()">➕ Sətir əlavə et</button>
                    </div>
                    <div class="table-responsive">
                        <table class="onec-table" id="docInventoryTable">
                            <thead>
                                <tr>
                                    <th style="width:30px;">№</th>
                                    <th>Məhsul (Product)</th>
                                    <th style="width:90px;">Miqdar</th>
                                    ${(isSales || isSupp) ? `
                                        <th style="width:100px;">Qiymət</th>
                                        <th style="width:110px;">Məbləğ</th>
                                        <th style="width:90px;">ƏDV (%)</th>
                                        <th style="width:100px;">ƏDV Məbləği</th>
                                        <th style="width:120px;">Yekun (AZN)</th>
                                    ` : ''}
                                    <th style="width:40px; text-align:center;">Sil</th>
                                </tr>
                            </thead>
                            <tbody id="docInventoryTbody">
                                ${items.map((it, idx) => this.renderInventoryRowHtml(idx + 1, it, isSales || isSupp)).join("")}
                            </tbody>
                        </table>
                    </div>
                    ${(isSales || isSupp) ? `
                        <div class="doc-totals-box">
                            <div class="doc-total-item">
                                <span class="lbl">ƏDV-siz cəmi:</span>
                                <span class="val" id="docSubtotalDisplay">0.00 AZN</span>
                            </div>
                            <div class="doc-total-item">
                                <span class="lbl">ƏDV cəmi:</span>
                                <span class="val" id="docVatTotalDisplay">0.00 AZN</span>
                            </div>
                            <div class="doc-total-item grand-total">
                                <span class="lbl">YEKUN:</span>
                                <span class="val" id="docGrandTotalDisplay">0.00 AZN</span>
                            </div>
                        </div>
                    ` : ''}
                </div>
            `;
        }

        return `
            <div class="form-grid">
                ${headerFields}
            </div>
            ${tsHtml}
        `;
    },

    renderInventoryRowHtml(lineNum, item = {}, showPricing = true) {
        return `
            <tr class="inv-row">
                <td style="text-align:center;" class="line-num">${lineNum}</td>
                <td>
                    <select class="form-control row-product-id" onchange="App.onRowProductChange(this)">
                        <option value="">-- Məhsul seçin --</option>
                        ${this.cache.products.map(p => `
                            <option value="${p.id}" ${item.product_id == p.id ? 'selected' : ''}>${p.code} - ${p.description}</option>
                        `).join("")}
                    </select>
                </td>
                <td>
                    <input type="number" step="0.001" class="form-control row-qty num-cell" value="${item.quantity || 1}" oninput="App.recalcRow(this)">
                </td>
                ${showPricing ? `
                    <td>
                        <input type="number" step="0.01" class="form-control row-price num-cell" value="${item.price || 0}" oninput="App.recalcRow(this)">
                    </td>
                    <td>
                        <input type="number" step="0.01" class="form-control row-amount num-cell" value="${item.amount || 0}" readonly style="background:#f9f9f9;">
                    </td>
                    <td>
                        <select class="form-control row-vat-id" onchange="App.recalcRow(this)">
                            ${this.cache.vatRates.map(v => `
                                <option value="${v.id}" data-rate="${v.rate}" ${item.vat_rate_id == v.id ? 'selected' : ''}>${v.description}</option>
                            `).join("")}
                        </select>
                    </td>
                    <td>
                        <input type="number" step="0.01" class="form-control row-vat-amt num-cell" value="${item.vat_amount || 0}" readonly style="background:#f9f9f9;">
                    </td>
                    <td>
                        <input type="number" step="0.01" class="form-control row-total num-cell" value="${item.total || 0}" readonly style="background:#fff9e6; font-weight:bold;">
                    </td>
                ` : ''}
                <td style="text-align:center;">
                    <button type="button" class="btn btn-danger" style="padding:2px 6px; font-size:11px;" onclick="App.removeDocInventoryRow(this)">🗑️</button>
                </td>
            </tr>
        `;
    },

    addDocInventoryRow() {
        const tbody = document.getElementById("docInventoryTbody");
        if (!tbody) return;
        const lineNum = tbody.children.length + 1;
        const isPricing = this.activeDoc.doc_type.includes("Invoice");
        tbody.insertAdjacentHTML("beforeend", this.renderInventoryRowHtml(lineNum, {}, isPricing));
    },

    removeDocInventoryRow(btn) {
        const tr = btn.closest("tr");
        tr.remove();
        this.recalcDocTotals();
    },

    async onRowProductChange(select) {
        const tr = select.closest("tr");
        const prodId = parseInt(select.value);
        if (!prodId) return;

        const prod = this.cache.products.find(p => p.id === prodId);
        if (prod && prod.vat_rate_id) {
            const vatSelect = tr.querySelector(".row-vat-id");
            if (vatSelect) vatSelect.value = prod.vat_rate_id;
        }

        // Qiymət registrindən cari satış qiymətini avtomatik çək
        if (this.activeDoc.doc_type === "SalesInvoice") {
            const ptSelect = document.getElementById("doc_price_type_id");
            const ptId = ptSelect ? ptSelect.value : 1;
            try {
                const res = await fetch(`/api/prices/get?price_type_id=${ptId}&product_id=${prodId}`).then(r => r.json());
                if (res.success && res.price) {
                    const priceInp = tr.querySelector(".row-price");
                    if (priceInp) priceInp.value = res.price;
                }
            } catch (e) {}
        }
        this.recalcRow(select);
    },

    recalcRow(elem) {
        const tr = elem.closest("tr");
        const qty = parseFloat(tr.querySelector(".row-qty")?.value || 0);
        const price = parseFloat(tr.querySelector(".row-price")?.value || 0);
        const amt = Math.round(qty * price * 100) / 100;

        const vatSelect = tr.querySelector(".row-vat-id");
        let vatRate = 18.0;
        if (vatSelect && vatSelect.selectedOptions[0]) {
            vatRate = parseFloat(vatSelect.selectedOptions[0].getAttribute("data-rate") || 0);
        }

        const vatAmt = Math.round(amt * (vatRate / 100) * 100) / 100;
        const tot = Math.round((amt + vatAmt) * 100) / 100;

        const amtInp = tr.querySelector(".row-amount");
        const vatInp = tr.querySelector(".row-vat-amt");
        const totInp = tr.querySelector(".row-total");

        if (amtInp) amtInp.value = amt.toFixed(2);
        if (vatInp) vatInp.value = vatAmt.toFixed(2);
        if (totInp) totInp.value = tot.toFixed(2);

        this.recalcDocTotals();
    },

    recalcDocTotals() {
        let subtotal = 0.0;
        let vatTotal = 0.0;
        let grandTotal = 0.0;

        document.querySelectorAll("#docInventoryTbody tr").forEach(tr => {
            const amt = parseFloat(tr.querySelector(".row-amount")?.value || 0);
            const vat = parseFloat(tr.querySelector(".row-vat-amt")?.value || 0);
            const tot = parseFloat(tr.querySelector(".row-total")?.value || 0);
            subtotal += amt;
            vatTotal += vat;
            grandTotal += tot;
        });

        const subDisp = document.getElementById("docSubtotalDisplay");
        const vatDisp = document.getElementById("docVatTotalDisplay");
        const grandDisp = document.getElementById("docGrandTotalDisplay");

        if (subDisp) subDisp.innerText = subtotal.toFixed(2) + " AZN";
        if (vatDisp) vatDisp.innerText = vatTotal.toFixed(2) + " AZN";
        if (grandDisp) grandDisp.innerText = grandTotal.toFixed(2) + " AZN";
    },

    attachDocFormEvents() {
        document.getElementById("btnSaveDoc").onclick = () => this.saveActiveDoc(false);
        document.getElementById("btnPostAndClose").onclick = () => this.saveActiveDoc(true);
        document.getElementById("btnUnpostDoc").onclick = () => this.unpostActiveDoc();
        document.getElementById("btnShowRecords").onclick = () => this.showRecordsModal(this.activeDoc.doc_type, this.activeDoc.id);
        document.getElementById("btnPrintDoc").onclick = () => this.printDocument(this.activeDoc.doc_type, this.activeDoc.id);
        this.recalcDocTotals();
    },

    gatherDocFormData() {
        const data = {
            id: this.activeDoc.id,
            number: document.getElementById("doc_number")?.value || "",
            date: document.getElementById("doc_date")?.value || "",
            comment: document.getElementById("doc_comment")?.value || "",
            customer_id: document.getElementById("doc_customer_id")?.value || null,
            supplier_id: document.getElementById("doc_supplier_id")?.value || null,
            warehouse_id: document.getElementById("doc_warehouse_id")?.value || null,
            warehouse_receiver_id: document.getElementById("doc_warehouse_receiver_id")?.value || null,
            price_type_id: document.getElementById("doc_price_type_id")?.value || 1,
            cash_account_id: document.getElementById("doc_cash_account_id")?.value || null,
            bank_account_id: document.getElementById("doc_bank_account_id")?.value || null,
            counterparty_id: document.getElementById("doc_counterparty_id")?.value || null,
            payment_amount: parseFloat(document.getElementById("doc_payment_amount")?.value || 0),
            Inventory: []
        };

        document.querySelectorAll("#docInventoryTbody tr").forEach((tr, idx) => {
            const pId = tr.querySelector(".row-product-id")?.value;
            if (pId) {
                data.Inventory.push({
                    product_id: parseInt(pId),
                    quantity: parseFloat(tr.querySelector(".row-qty")?.value || 1),
                    price: parseFloat(tr.querySelector(".row-price")?.value || 0),
                    amount: parseFloat(tr.querySelector(".row-amount")?.value || 0),
                    vat_rate_id: parseInt(tr.querySelector(".row-vat-id")?.value || 1),
                    vat_amount: parseFloat(tr.querySelector(".row-vat-amt")?.value || 0),
                    total: parseFloat(tr.querySelector(".row-total")?.value || 0)
                });
            }
        });

        return data;
    },

    async saveActiveDoc(andPost = false) {
        const payload = this.gatherDocFormData();
        payload.auto_post = andPost;

        try {
            const res = await fetch(`/api/documents/${this.activeDoc.doc_type}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            }).then(r => r.json());

            if (!res.success) throw new Error(res.error);

            this.closeDocModal();
            this.refreshCurrentView();
        } catch (e) {
            alert("Sənəd saxlanılarkən xəta: " + e.message);
        }
    },

    async unpostActiveDoc() {
        if (!confirm("Sənədin təsdiqini ləğv etmək istəyirsiniz?")) return;
        try {
            const res = await fetch(`/api/documents/${this.activeDoc.doc_type}/${this.activeDoc.id}/unpost`, { method: "POST" }).then(r => r.json());
            if (!res.success) throw new Error(res.error);
            this.closeDocModal();
            this.refreshCurrentView();
        } catch (e) {
            alert("Təsdiq ləğv edilərkən xəta: " + e.message);
        }
    },

    async postDocFromJournal(docType, docId) {
        try {
            const res = await fetch(`/api/documents/${docType}/${docId}/post`, { method: "POST" }).then(r => r.json());
            if (!res.success) throw new Error(res.error);
            this.refreshCurrentView();
        } catch (e) {
            alert("Təsdiq xətası: " + e.message);
        }
    },

    async unpostDocFromJournal(docType, docId) {
        try {
            const res = await fetch(`/api/documents/${docType}/${docId}/unpost`, { method: "POST" }).then(r => r.json());
            if (!res.success) throw new Error(res.error);
            this.refreshCurrentView();
        } catch (e) {
            alert("Təsdiq ləğv xətası: " + e.message);
        }
    },

    async deleteDocFromJournal(docType, docId) {
        if (!confirm("Bu sənədi və onun bütün registr qeydlərini silmək istədiyinizə əminsiniz?")) return;
        try {
            const res = await fetch(`/api/documents/${docType}/${docId}`, { method: "DELETE" }).then(r => r.json());
            if (!res.success) throw new Error(res.error);
            this.refreshCurrentView();
        } catch (e) {
            alert("Silinmə xətası: " + e.message);
        }
    },

    printDocument(docType, docId) {
        const url = `/api/documents/${docType}/${docId}/print?company=${this.currentCompanyId}`;
        window.open(url, "_blank");
    },

    // ====================================================================
    // SƏNƏDİN HƏRƏKƏTLƏRİ (1C: ДВИЖЕНИЯ ДОКУМЕНТА)
    // ====================================================================
    async showRecordsModal(docType, docId) {
        const modal = document.getElementById("recordsModalBackdrop");
        const body = document.getElementById("recordsModalBody");
        body.innerHTML = `<div style="padding:20px; text-align:center;">Qeydlər yüklənir...</div>`;
        modal.style.display = "flex";

        try {
            const res = await fetch(`/api/documents/${docType}/${docId}/records`).then(r => r.json());
            if (!res.success) throw new Error(res.error);
            const recs = res.records || {};
            const regNames = Object.keys(recs);

            if (regNames.length === 0) {
                body.innerHTML = `<div style="padding:20px; text-align:center; color:#666;">Bu sənədin təsdiq olunmuş heç bir registr hərəkəti yoxdur.</div>`;
                return;
            }

            let tabsHtml = `<div class="doc-tabs">`;
            regNames.forEach((rName, idx) => {
                tabsHtml += `<button class="doc-tab-btn ${idx === 0 ? 'active' : ''}" onclick="App.switchRecordsTab('${rName}')" data-reg="${rName}">${rName} (${recs[rName].length})</button>`;
            });
            tabsHtml += `</div>`;

            let tablesHtml = `<div id="recordsTablesContainer">`;
            regNames.forEach((rName, idx) => {
                tablesHtml += `<div class="reg-table-view" id="regTab_${rName}" style="display:${idx === 0 ? 'block' : 'none'};">
                    ${this.renderRegisterRecordsTable(rName, recs[rName])}
                </div>`;
            });
            tablesHtml += `</div>`;

            body.innerHTML = tabsHtml + tablesHtml;
        } catch (e) {
            body.innerHTML = `<div style="color:red; padding:20px;">Qeydlər yüklənərkən xəta: ${e.message}</div>`;
        }
    },

    switchRecordsTab(regName) {
        document.querySelectorAll(".doc-tab-btn").forEach(b => b.classList.remove("active"));
        document.querySelector(`.doc-tab-btn[data-reg="${regName}"]`)?.classList.add("active");
        document.querySelectorAll(".reg-table-view").forEach(t => t.style.display = "none");
        document.getElementById(`regTab_${regName}`).style.display = "block";
    },

    renderRegisterRecordsTable(regName, rows) {
        if (!rows || rows.length === 0) return "<p>Qeyd yoxdur</p>";
        const keys = Object.keys(rows[0]).filter(k => !k.includes("recorder_id") && !k.includes("id"));

        return `
            <div class="table-responsive">
                <table class="onec-table">
                    <thead>
                        <tr>
                            <th style="width:30px;">№</th>
                            <th style="width:60px;">Növ</th>
                            ${keys.map(k => `<th>${k}</th>`).join("")}
                        </tr>
                    </thead>
                    <tbody>
                        ${rows.map((r, idx) => `
                            <tr>
                                <td style="text-align:center;">${idx + 1}</td>
                                <td style="text-align:center;">
                                    ${r.record_type === 1 ? '<span style="color:green; font-weight:bold;">+ Giriş</span>' : (r.record_type === -1 ? '<span style="color:red; font-weight:bold;">- Çıxış</span>' : 'Dövriyyə')}
                                </td>
                                ${keys.map(k => `<td>${r[k] !== null ? r[k] : ''}</td>`).join("")}
                            </tr>
                        `).join("")}
                    </tbody>
                </table>
            </div>
        `;
    },

    closeRecordsModal() {
        document.getElementById("recordsModalBackdrop").style.display = "none";
    },

    // ====================================================================
    // HESABATLAR GÖRÜNÜŞÜ (REPORTS VIEW)
    // ====================================================================
    showReport(repType, title) {
        this.currentView = { type: "report", name: repType, title };
        const ws = document.getElementById("workspace");

        ws.innerHTML = `
            <div class="view-container">
                <div class="view-header">
                    <div class="view-title">📈 ${title}</div>
                    <div class="view-actions">
                        <button class="btn btn-primary" onclick="App.generateReport()">⚡ Yarat (Generate)</button>
                        <button class="btn btn-excel" onclick="App.exportReport('xlsx')">📥 Excel (.xlsx)</button>
                        <button class="btn btn-secondary" onclick="App.exportReport('csv')">📄 CSV İxrac</button>
                    </div>
                </div>
                <div class="view-filter-bar" id="reportFilterBar">
                    <div class="filter-item">
                        <label>Tarixdən:</label>
                        <input type="date" id="repDateFrom" class="form-control">
                    </div>
                    <div class="filter-item">
                        <label>Tarixədək:</label>
                        <input type="date" id="repDateTo" class="form-control">
                    </div>
                    ${this.getReportExtraFiltersHtml(repType)}
                </div>
                <div class="table-responsive" id="reportTableContainer">
                    <div style="padding:40px; text-align:center; color:#777;">
                        Hesabatı görmək üçün yuxarıdakı <strong>"Yarat"</strong> düyməsinə klikləyin.
                    </div>
                </div>
            </div>
        `;

        this.generateReport();
    },

    getReportExtraFiltersHtml(repType) {
        if (repType === "Sales" || repType === "ProfitOnSales" || repType === "CustomerBalance") {
            return `
                <div class="filter-item">
                    <label>Müştəri:</label>
                    <select id="repCounterpartyId" class="form-control">
                        <option value="">-- Hamısı --</option>
                        ${this.cache.counterparties.filter(c => c.customer).map(c => `<option value="${c.id}">${c.description}</option>`).join("")}
                    </select>
                </div>
            `;
        } else if (repType === "Purchases" || repType === "SupplierBalance") {
            return `
                <div class="filter-item">
                    <label>Təchizatçı:</label>
                    <select id="repCounterpartyId" class="form-control">
                        <option value="">-- Hamısı --</option>
                        ${this.cache.counterparties.filter(c => c.supplier).map(c => `<option value="${c.id}">${c.description}</option>`).join("")}
                    </select>
                </div>
            `;
        } else if (repType === "StockStatement" || repType === "AvailableStock") {
            return `
                <div class="filter-item">
                    <label>Anbar:</label>
                    <select id="repWarehouseId" class="form-control">
                        <option value="">-- Hamısı --</option>
                        ${this.cache.warehouses.map(w => `<option value="${w.id}">${w.description}</option>`).join("")}
                    </select>
                </div>
            `;
        }
        return "";
    },

    async generateReport() {
        const container = document.getElementById("reportTableContainer");
        if (!container) return;
        container.innerHTML = `<div style="padding:20px; text-align:center;">Hesabat hesablanır...</div>`;

        const repType = this.currentView.name;
        const params = {
            date_from: document.getElementById("repDateFrom")?.value || "",
            date_to: document.getElementById("repDateTo")?.value || "",
            counterparty_id: document.getElementById("repCounterpartyId")?.value || "",
            warehouse_id: document.getElementById("repWarehouseId")?.value || ""
        };

        const qs = new URLSearchParams(params).toString();
        try {
            const res = await fetch(`/api/reports/${repType}?${qs}`).then(r => r.json());
            if (!res.success) throw new Error(res.error);
            const rep = res.report;
            container.innerHTML = this.renderReportTableHtml(repType, rep);
        } catch (e) {
            container.innerHTML = `<div style="color:red; padding:20px;">Hesabat xətası: ${e.message}</div>`;
        }
    },

    renderReportTableHtml(repType, rep) {
        const items = rep.items || [];
        const t = rep.totals || {};

        if (repType === "Sales") {
            return `
                <table class="onec-table">
                    <thead>
                        <tr>
                            <th>Tarix</th>
                            <th>Qaimə №</th>
                            <th>Müştəri</th>
                            <th>Məhsul</th>
                            <th style="text-align:right;">Miqdar</th>
                            <th style="text-align:right;">ƏDV-siz Məbləğ</th>
                            <th style="text-align:right;">ƏDV Məbləği</th>
                            <th style="text-align:right;">Yekun (AZN)</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${items.map(i => `
                            <tr>
                                <td>${i.period.split(" ")[0]}</td>
                                <td><strong>${i.recorder_number}</strong></td>
                                <td>${i.customer_name}</td>
                                <td>${i.product_name}</td>
                                <td class="num-cell">${i.quantity.toFixed(2)}</td>
                                <td class="num-cell">${i.amount.toFixed(2)}</td>
                                <td class="num-cell">${i.vat_amount.toFixed(2)}</td>
                                <td class="num-cell" style="font-weight:bold;">${i.total_amount.toFixed(2)}</td>
                            </tr>
                        `).join("")}
                    </tbody>
                    <tfoot>
                        <tr>
                            <td colspan="4" style="text-align:right;">CƏMİ:</td>
                            <td class="num-cell">${t.quantity?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.amount?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.vat_amount?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell" style="color:#b25900; font-size:13px;">${t.total_amount?.toFixed(2) || "0.00"} AZN</td>
                        </tr>
                    </tfoot>
                </table>
            `;
        } else if (repType === "Purchases") {
            return `
                <table class="onec-table">
                    <thead>
                        <tr>
                            <th>Tarix</th>
                            <th>Qaimə №</th>
                            <th>Təchizatçı</th>
                            <th>Məhsul</th>
                            <th style="text-align:right;">Miqdar</th>
                            <th style="text-align:right;">ƏDV-siz Məbləğ</th>
                            <th style="text-align:right;">ƏDV Məbləği</th>
                            <th style="text-align:right;">Yekun (AZN)</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${items.map(i => `
                            <tr>
                                <td>${i.period.split(" ")[0]}</td>
                                <td><strong>${i.recorder_number}</strong></td>
                                <td>${i.supplier_name}</td>
                                <td>${i.product_name}</td>
                                <td class="num-cell">${i.quantity.toFixed(2)}</td>
                                <td class="num-cell">${i.amount.toFixed(2)}</td>
                                <td class="num-cell">${i.vat_amount.toFixed(2)}</td>
                                <td class="num-cell" style="font-weight:bold;">${i.total_amount.toFixed(2)}</td>
                            </tr>
                        `).join("")}
                    </tbody>
                    <tfoot>
                        <tr>
                            <td colspan="4" style="text-align:right;">CƏMİ:</td>
                            <td class="num-cell">${t.quantity?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.amount?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.vat_amount?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell" style="color:#b25900; font-size:13px;">${t.total_amount?.toFixed(2) || "0.00"} AZN</td>
                        </tr>
                    </tfoot>
                </table>
            `;
        } else if (repType === "ProfitOnSales") {
            return `
                <table class="onec-table">
                    <thead>
                        <tr>
                            <th>Tarix</th>
                            <th>Qaimə №</th>
                            <th>Müştəri</th>
                            <th>Məhsul</th>
                            <th style="text-align:right;">Miqdar</th>
                            <th style="text-align:right;">Satış Gəliri</th>
                            <th style="text-align:right;">Maya Dəyəri (COGS)</th>
                            <th style="text-align:right;">Mənfəət</th>
                            <th style="text-align:right;">Rentabellik (%)</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${items.map(i => `
                            <tr>
                                <td>${i.period.split(" ")[0]}</td>
                                <td><strong>${i.recorder_number}</strong></td>
                                <td>${i.customer_name}</td>
                                <td>${i.product_name}</td>
                                <td class="num-cell">${i.quantity.toFixed(2)}</td>
                                <td class="num-cell">${i.sales_revenue.toFixed(2)}</td>
                                <td class="num-cell">${i.cogs_amount.toFixed(2)}</td>
                                <td class="num-cell" style="font-weight:bold; color:${i.gross_profit >= 0 ? '#2e7d32' : '#d32f2f'};">${i.gross_profit.toFixed(2)}</td>
                                <td class="num-cell">${i.profit_margin.toFixed(1)}%</td>
                            </tr>
                        `).join("")}
                    </tbody>
                    <tfoot>
                        <tr>
                            <td colspan="5" style="text-align:right;">CƏMİ:</td>
                            <td class="num-cell">${t.sales_revenue?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.cogs_amount?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell" style="color:#2e7d32; font-weight:bold;">${t.gross_profit?.toFixed(2) || "0.00"} AZN</td>
                            <td class="num-cell">${t.profit_margin?.toFixed(1) || "0.0"}%</td>
                        </tr>
                    </tfoot>
                </table>
            `;
        } else if (repType === "CustomerBalance") {
            return `
                <table class="onec-table">
                    <thead>
                        <tr>
                            <th>Kod</th>
                            <th>Müştəri</th>
                            <th>VÖEN</th>
                            <th style="text-align:right;">Əvvəl Qalıq</th>
                            <th style="text-align:right;">Satış (Debet)</th>
                            <th style="text-align:right;">Ödəniş (Kredit)</th>
                            <th style="text-align:right;">Son Qalıq (Borc)</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${items.map(i => `
                            <tr>
                                <td>${i.customer_code}</td>
                                <td><strong>${i.customer_name}</strong></td>
                                <td>${i.customer_tin || "—"}</td>
                                <td class="num-cell">${i.opening_balance.toFixed(2)}</td>
                                <td class="num-cell">${i.sales_amount.toFixed(2)}</td>
                                <td class="num-cell">${i.paid_amount.toFixed(2)}</td>
                                <td class="num-cell" style="font-weight:bold; color:${i.closing_balance > 0 ? '#d32f2f' : '#2e7d32'};">${i.closing_balance.toFixed(2)}</td>
                            </tr>
                        `).join("")}
                    </tbody>
                    <tfoot>
                        <tr>
                            <td colspan="3" style="text-align:right;">CƏMİ:</td>
                            <td class="num-cell">${t.opening_balance?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.sales_amount?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.paid_amount?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell" style="color:#d32f2f; font-weight:bold;">${t.closing_balance?.toFixed(2) || "0.00"} AZN</td>
                        </tr>
                    </tfoot>
                </table>
            `;
        } else if (repType === "SupplierBalance") {
            return `
                <table class="onec-table">
                    <thead>
                        <tr>
                            <th>Kod</th>
                            <th>Təchizatçı</th>
                            <th>VÖEN</th>
                            <th style="text-align:right;">Əvvəl Qalıq</th>
                            <th style="text-align:right;">Alış (Kredit)</th>
                            <th style="text-align:right;">Ödəniş (Debet)</th>
                            <th style="text-align:right;">Son Qalıq (Borc)</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${items.map(i => `
                            <tr>
                                <td>${i.supplier_code}</td>
                                <td><strong>${i.supplier_name}</strong></td>
                                <td>${i.supplier_tin || "—"}</td>
                                <td class="num-cell">${i.opening_balance.toFixed(2)}</td>
                                <td class="num-cell">${i.purchases_amount.toFixed(2)}</td>
                                <td class="num-cell">${i.paid_amount.toFixed(2)}</td>
                                <td class="num-cell" style="font-weight:bold;">${i.closing_balance.toFixed(2)}</td>
                            </tr>
                        `).join("")}
                    </tbody>
                    <tfoot>
                        <tr>
                            <td colspan="3" style="text-align:right;">CƏMİ:</td>
                            <td class="num-cell">${t.opening_balance?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.purchases_amount?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.paid_amount?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell" style="font-weight:bold;">${t.closing_balance?.toFixed(2) || "0.00"} AZN</td>
                        </tr>
                    </tfoot>
                </table>
            `;
        } else if (repType === "StockStatement") {
            return `
                <table class="onec-table">
                    <thead>
                        <tr>
                            <th>Anbar</th>
                            <th>Məhsul</th>
                            <th style="text-align:right;">Əvvəl (M)</th>
                            <th style="text-align:right;">Əvvəl (AZN)</th>
                            <th style="text-align:right;">Mədaxil (M)</th>
                            <th style="text-align:right;">Mədaxil (AZN)</th>
                            <th style="text-align:right;">Məxaric (M)</th>
                            <th style="text-align:right;">Məxaric (AZN)</th>
                            <th style="text-align:right;">Son Qalıq (M)</th>
                            <th style="text-align:right;">Son Qalıq (AZN)</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${items.map(i => `
                            <tr>
                                <td>${i.warehouse_name}</td>
                                <td><strong>${i.product_name}</strong></td>
                                <td class="num-cell">${i.open_qty.toFixed(2)}</td>
                                <td class="num-cell">${i.open_amt.toFixed(2)}</td>
                                <td class="num-cell">${i.in_qty.toFixed(2)}</td>
                                <td class="num-cell">${i.in_amt.toFixed(2)}</td>
                                <td class="num-cell">${i.out_qty.toFixed(2)}</td>
                                <td class="num-cell">${i.out_amt.toFixed(2)}</td>
                                <td class="num-cell" style="font-weight:bold;">${i.close_qty.toFixed(2)}</td>
                                <td class="num-cell" style="font-weight:bold;">${i.close_amt.toFixed(2)}</td>
                            </tr>
                        `).join("")}
                    </tbody>
                    <tfoot>
                        <tr>
                            <td colspan="2" style="text-align:right;">CƏMİ:</td>
                            <td class="num-cell">${t.open_qty?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.open_amt?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.in_qty?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.in_amt?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.out_qty?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.out_amt?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell" style="font-weight:bold;">${t.close_qty?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell" style="font-weight:bold; color:#b25900;">${t.close_amt?.toFixed(2) || "0.00"} AZN</td>
                        </tr>
                    </tfoot>
                </table>
            `;
        } else if (repType === "AvailableStock") {
            return `
                <table class="onec-table">
                    <thead>
                        <tr>
                            <th>Anbar</th>
                            <th>Kod</th>
                            <th>Məhsul</th>
                            <th>Vahid</th>
                            <th style="text-align:right;">Mövcud Miqdar</th>
                            <th style="text-align:right;">Orta Maya Dəyəri</th>
                            <th style="text-align:right;">Ümumi Dəyər (AZN)</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${items.map(i => `
                            <tr>
                                <td>${i.warehouse_name}</td>
                                <td>${i.product_code}</td>
                                <td><strong>${i.product_name}</strong></td>
                                <td>${i.unit_name || 'əd'}</td>
                                <td class="num-cell" style="font-weight:bold;">${i.available_quantity.toFixed(2)}</td>
                                <td class="num-cell">${i.unit_cost.toFixed(2)}</td>
                                <td class="num-cell">${i.total_cost.toFixed(2)}</td>
                            </tr>
                        `).join("")}
                    </tbody>
                    <tfoot>
                        <tr>
                            <td colspan="4" style="text-align:right;">CƏMİ:</td>
                            <td class="num-cell">${t.available_quantity?.toFixed(2) || "0.00"}</td>
                            <td></td>
                            <td class="num-cell" style="color:#b25900; font-weight:bold;">${t.total_cost?.toFixed(2) || "0.00"} AZN</td>
                        </tr>
                    </tfoot>
                </table>
            `;
        } else if (repType === "CashStatement") {
            return `
                <table class="onec-table">
                    <thead>
                        <tr>
                            <th>Hesab</th>
                            <th>Növ</th>
                            <th style="text-align:right;">Əvvəl Qalıq</th>
                            <th style="text-align:right;">Mədaxil (Receipt)</th>
                            <th style="text-align:right;">Məxaric (Expense)</th>
                            <th style="text-align:right;">Son Qalıq (AZN)</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${items.map(i => `
                            <tr>
                                <td><strong>${i.account_name}</strong></td>
                                <td>${i.cash_type}</td>
                                <td class="num-cell">${i.opening_balance.toFixed(2)}</td>
                                <td class="num-cell" style="color:#2e7d32;">+${i.receipt_amount.toFixed(2)}</td>
                                <td class="num-cell" style="color:#d32f2f;">-${i.expense_amount.toFixed(2)}</td>
                                <td class="num-cell" style="font-weight:bold;">${i.closing_balance.toFixed(2)}</td>
                            </tr>
                        `).join("")}
                    </tbody>
                    <tfoot>
                        <tr>
                            <td colspan="2" style="text-align:right;">CƏMİ:</td>
                            <td class="num-cell">${t.opening_balance?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.receipt_amount?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell">${t.expense_amount?.toFixed(2) || "0.00"}</td>
                            <td class="num-cell" style="color:#b25900; font-weight:bold;">${t.closing_balance?.toFixed(2) || "0.00"} AZN</td>
                        </tr>
                    </tfoot>
                </table>
            `;
        } else if (repType === "PriceList") {
            return `
                <table class="onec-table">
                    <thead>
                        <tr>
                            <th>Qiymət Növü</th>
                            <th>Kod</th>
                            <th>Məhsul</th>
                            <th>Vahid</th>
                            <th>ƏDV Dərəcəsi</th>
                            <th style="text-align:right;">Qiymət (AZN)</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${items.map(i => `
                            <tr>
                                <td>${i.price_type_name || 'Standart'}</td>
                                <td>${i.product_code}</td>
                                <td><strong>${i.product_name}</strong></td>
                                <td>${i.unit_name || 'əd'}</td>
                                <td>${i.vat_rate_name || 'ƏDV 18%'}</td>
                                <td class="num-cell" style="font-weight:bold; color:#1976d2;">${i.price.toFixed(2)}</td>
                            </tr>
                        `).join("")}
                    </tbody>
                </table>
            `;
        }

        return "<p>Hesabat göstərilə bilmədi</p>";
    },

    exportReport(format = "xlsx") {
        const repType = this.currentView.name;
        const params = {
            format,
            date_from: document.getElementById("repDateFrom")?.value || "",
            date_to: document.getElementById("repDateTo")?.value || "",
            counterparty_id: document.getElementById("repCounterpartyId")?.value || "",
            warehouse_id: document.getElementById("repWarehouseId")?.value || ""
        };
        const qs = new URLSearchParams(params).toString();
        window.location.href = `/api/reports/${repType}/export?${qs}&company=${this.currentCompanyId}`;
    },

    // ====================================================================
    // SORAQÇA İDARƏETMƏSİ (CATALOG MANAGEMENT)
    // ====================================================================
    async showCatalogList(catName, title, filter = {}) {
        this.currentView = { type: "catalog", name: catName, title, filter };
        const ws = document.getElementById("workspace");

        ws.innerHTML = `
            <div class="view-container">
                <div class="view-header">
                    <div class="view-title">📂 ${title}</div>
                    <div class="view-actions">
                        <button class="btn btn-primary" onclick="App.createNewCatalogItem('${catName}')">➕ Yeni element</button>
                        ${catName in { Products: 1, Counterparties: 1 } ? `
                            <button class="btn btn-secondary" onclick="App.openImportModal('${catName.toLowerCase()}')">📥 İdxal (CSV/TXT)</button>
                        ` : ''}
                        <button class="btn btn-secondary" onclick="App.refreshCurrentView()">🔄 Yenilə</button>
                    </div>
                </div>
                <div class="view-filter-bar">
                    <div class="filter-item">
                        <label>Axtarış:</label>
                        <input type="text" id="catSearchInput" class="form-control" placeholder="Ad və ya kod..." oninput="App.applyCatSearch()">
                    </div>
                </div>
                <div class="table-responsive" id="catTableContainer">
                    <div style="padding:20px; text-align:center;">Elementlər yüklənir...</div>
                </div>
            </div>
        `;

        await this.loadCatalogData(catName, filter);
    },

    async loadCatalogData(catName, filter = {}) {
        const container = document.getElementById("catTableContainer");
        if (!container) return;

        try {
            const qs = new URLSearchParams(filter).toString();
            const res = await fetch(`/api/catalogs/${catName}?${qs}`).then(r => r.json());
            if (!res.success) throw new Error(res.error);
            const items = res.items || [];

            container.innerHTML = `
                <table class="onec-table">
                    <thead>
                        <tr>
                            <th style="width:100px;">Kod</th>
                            <th>Təsvir / Ad</th>
                            ${catName === "Products" ? '<th>Vahid</th><th>Növ</th><th>ƏDV Dərəcəsi</th>' : ''}
                            ${catName === "Counterparties" ? '<th>VÖEN</th><th>Telefon</th><th>Rol</th>' : ''}
                            ${catName === "BankAccounts" ? '<th>Bank</th><th>IBAN</th>' : ''}
                            <th style="width:100px; text-align:center;">Əməliyyatlar</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${items.map(it => `
                            <tr>
                                <td>${it.code || it.id}</td>
                                <td><strong>${it.description}</strong></td>
                                ${catName === "Products" ? `
                                    <td>${it.unit_name || 'əd'}</td>
                                    <td>${it.product_type === 'Service' ? 'Xidmət' : 'Məhsul'}</td>
                                    <td>${it.vat_rate_name || '18%'}</td>
                                ` : ''}
                                ${catName === "Counterparties" ? `
                                    <td>${it.tin || '—'}</td>
                                    <td>${it.phone || '—'}</td>
                                    <td>${it.customer ? 'Müştəri' : ''} ${it.supplier ? 'Təchizatçı' : ''}</td>
                                ` : ''}
                                ${catName === "BankAccounts" ? `
                                    <td>${it.bank || '—'}</td>
                                    <td>${it.iban || '—'}</td>
                                ` : ''}
                                <td style="text-align:center;">
                                    <button class="btn btn-secondary" style="padding:2px 6px; font-size:11px;" onclick="App.editCatalogItem('${catName}', ${it.id})">✏️</button>
                                    <button class="btn btn-danger" style="padding:2px 6px; font-size:11px;" onclick="App.deleteCatalogItem('${catName}', ${it.id})">❌</button>
                                </td>
                            </tr>
                        `).join("") || '<tr><td colspan="6" style="text-align:center; padding:20px;">Heç bir element tapılmadı</td></tr>'}
                    </tbody>
                </table>
            `;
        } catch (e) {
            container.innerHTML = `<div style="color:red; padding:20px;">Xəta: ${e.message}</div>`;
        }
    },

    applyCatSearch() {
        const val = document.getElementById("catSearchInput")?.value || "";
        const f = { ...this.currentView.filter, search: val };
        this.loadCatalogData(this.currentView.name, f);
    },

    createNewCatalogItem(catName) {
        this.openCatModal(catName, { id: null, code: "", description: "" });
    },

    async editCatalogItem(catName, id) {
        try {
            const res = await fetch(`/api/catalogs/${catName}/${id}`).then(r => r.json());
            if (!res.success) throw new Error(res.error);
            this.openCatModal(catName, res.item);
        } catch (e) {
            alert("Element açılarkən xəta: " + e.message);
        }
    },

    openCatModal(catName, item) {
        const modal = document.getElementById("catModalBackdrop");
        const title = document.getElementById("catModalTitle");
        const body = document.getElementById("catModalBody");

        title.innerText = `${catName} — ${item.id ? 'Redaktə' : 'Yeni'}`;
        body.innerHTML = `
            <div class="form-group" style="margin-bottom:10px;">
                <label>Kod:</label>
                <input type="text" id="cat_item_code" class="form-control" value="${item.code || ''}" placeholder="Avtomatik">
            </div>
            <div class="form-group" style="margin-bottom:10px;">
                <label>Ad / Təsvir:</label>
                <input type="text" id="cat_item_desc" class="form-control" value="${item.description || ''}">
            </div>
            ${catName === "Products" ? `
                <div class="form-group" style="margin-bottom:10px;">
                    <label>Növ:</label>
                    <select id="cat_prod_type" class="form-control">
                        <option value="Inventory" ${item.product_type === 'Inventory' ? 'selected' : ''}>Məhsul (Inventory)</option>
                        <option value="Service" ${item.product_type === 'Service' ? 'selected' : ''}>Xidmət (Service)</option>
                    </select>
                </div>
            ` : ''}
            ${catName === "Counterparties" ? `
                <div class="form-group" style="margin-bottom:10px;">
                    <label>VÖEN:</label>
                    <input type="text" id="cat_cp_tin" class="form-control" value="${item.tin || ''}">
                </div>
                <div class="form-group" style="margin-bottom:10px;">
                    <label>Telefon:</label>
                    <input type="text" id="cat_cp_phone" class="form-control" value="${item.phone || ''}">
                </div>
            ` : ''}
        `;

        document.getElementById("btnSaveCat").onclick = async () => {
            const payload = {
                id: item.id,
                code: document.getElementById("cat_item_code")?.value || "",
                description: document.getElementById("cat_item_desc")?.value || ""
            };
            if (catName === "Products") {
                payload.product_type = document.getElementById("cat_prod_type")?.value || "Inventory";
            } else if (catName === "Counterparties") {
                payload.tin = document.getElementById("cat_cp_tin")?.value || "";
                payload.phone = document.getElementById("cat_cp_phone")?.value || "";
                payload.customer = 1;
                payload.supplier = 0;
            }

            try {
                const res = await fetch(`/api/catalogs/${catName}`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                }).then(r => r.json());
                if (!res.success) throw new Error(res.error);

                this.closeCatModal();
                await this.loadCommonCatalogs();
                this.refreshCurrentView();
            } catch (e) {
                alert("Yadda saxlama xətası: " + e.message);
            }
        };

        modal.style.display = "flex";
    },

    closeCatModal() {
        document.getElementById("catModalBackdrop").style.display = "none";
    },

    async deleteCatalogItem(catName, id) {
        if (!confirm("Elementi silmək istədiyinizə əminsiniz?")) return;
        try {
            const res = await fetch(`/api/catalogs/${catName}/${id}`, { method: "DELETE" }).then(r => r.json());
            if (!res.success) throw new Error(res.error);
            await this.loadCommonCatalogs();
            this.refreshCurrentView();
        } catch (e) {
            alert("Silinmə xətası: " + e.message);
        }
    },

    // ====================================================================
    // İDXAL MODALI (IMPORT)
    // ====================================================================
    openImportModal(type) {
        const modal = document.getElementById("importModalBackdrop");
        modal.style.display = "flex";
        document.getElementById("btnExecuteImport").onclick = async () => {
            const text = document.getElementById("importText").value;
            if (!text.trim()) return alert("Mətn daxil edin!");

            try {
                const res = await fetch(`/api/import/${type}`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ text })
                }).then(r => r.json());

                if (!res.success) throw new Error(res.error);
                alert(`Uğurla idxal edildi: ${res.result.imported} element`);
                this.closeImportModal();
                await this.loadCommonCatalogs();
                this.refreshCurrentView();
            } catch (e) {
                alert("İdxal xətası: " + e.message);
            }
        };
    },

    closeImportModal() {
        document.getElementById("importModalBackdrop").style.display = "none";
    },

    // ====================================================================
    // MÜHASİBAT GÖRÜNÜŞÜ (YEVMIYYƏ, BALANS, BAŞ KİTAB)
    // ====================================================================
    showAccounting(repType, title) {
        this.currentView = { type: "accounting", name: repType, title };
        const ws = document.getElementById("workspace");
        const showFilters = repType === "TrialBalance" || repType === "GeneralLedger" || repType === "Journal" || repType === "IncomeStatement";

        ws.innerHTML = `
            <div class="view-container">
                <div class="view-header">
                    <div class="view-title">📒 ${title}</div>
                    <div class="view-actions">
                        ${repType === "Journal" ? `<button class="btn btn-primary" onclick="App.openJournalModal()">✍️ Yeni yevmiyyə</button>` : ''}
                        <button class="btn btn-secondary" onclick="App.generateAccounting()">🔄 Yenilə</button>
                    </div>
                </div>
                ${showFilters ? `
                    <div class="view-filter-bar">
                        <div class="filter-item">
                            <label>Tarixdən:</label>
                            <input type="date" id="accDateFrom" class="form-control" onchange="App.generateAccounting()">
                        </div>
                        <div class="filter-item">
                            <label>Tarixədək:</label>
                            <input type="date" id="accDateTo" class="form-control" onchange="App.generateAccounting()">
                        </div>
                        ${repType === "GeneralLedger" ? `
                            <div class="filter-item">
                                <label>Hesab:</label>
                                <select id="accAccountSel" class="form-control" onchange="App.generateAccounting()"></select>
                            </div>
                        ` : ''}
                    </div>
                ` : ''}
                <div class="table-responsive" id="accountingContainer">
                    <div style="padding:30px; text-align:center; color:#777;">Hesabat hesablanır...</div>
                </div>
            </div>
        `;

        if (repType === "GeneralLedger") {
            this.loadAccountsForLedger();
        }
        this.generateAccounting();
    },

    async loadAccountsForLedger() {
        try {
            const res = await fetch("/api/accounting/chart").then(r => r.json());
            const sel = document.getElementById("accAccountSel");
            if (!sel) return;
            const accounts = res.accounts || [];
            sel.innerHTML = accounts.map(a => `<option value="${a.code}">${a.code} — ${a.name}</option>`).join("");
        } catch (e) {}
    },

    async generateAccounting() {
        const container = document.getElementById("accountingContainer");
        if (!container) return;
        container.innerHTML = `<div style="padding:30px; text-align:center; color:#777;">Hesabat hesablanır...</div>`;

        const repType = this.currentView.name;
        const params = new URLSearchParams({
            date_from: document.getElementById("accDateFrom")?.value || "",
            date_to: document.getElementById("accDateTo")?.value || ""
        });

        try {
            if (repType === "GeneralLedger") {
                const acc = document.getElementById("accAccountSel")?.value || "";
                params.set("account", acc);
                const res = await fetch(`/api/accounting/ledger?${params}`).then(r => r.json());
                if (!res.success) throw new Error(res.error);
                container.innerHTML = this.renderLedgerHtml(res.report);
            } else {
                const endpoint = {
                    TrialBalance: "trial-balance",
                    BalanceSheet: "balance-sheet",
                    IncomeStatement: "income-statement",
                    Journal: "journal"
                }[repType];
                const res = await fetch(`/api/accounting/${endpoint}?${params}`).then(r => r.json());
                if (!res.success) throw new Error(res.error);
                if (repType === "TrialBalance") container.innerHTML = this.renderTrialBalanceHtml(res.report);
                else if (repType === "BalanceSheet") container.innerHTML = this.renderBalanceSheetHtml(res.report);
                else if (repType === "IncomeStatement") container.innerHTML = this.renderIncomeStatementHtml(res.report);
                else if (repType === "Journal") container.innerHTML = this.renderJournalHtml(res.items);
            }
        } catch (e) {
            container.innerHTML = `<div style="color:red; padding:20px;">Hesabat xətası: ${e.message}</div>`;
        }
    },

    renderTrialBalanceHtml(rep) {
        const items = rep.items || [];
        const t = rep.totals || {};
        return `
            <table class="onec-table">
                <thead>
                    <tr>
                        <th>Hesab</th><th>Ad</th>
                        <th class="num-cell">Açılış (D)</th><th class="num-cell">Açılış (K)</th>
                        <th class="num-cell">Dövriyyə (D)</th><th class="num-cell">Dövriyyə (K)</th>
                        <th class="num-cell">Son qalıq (D)</th><th class="num-cell">Son qalıq (K)</th>
                    </tr>
                </thead>
                <tbody>
                    ${items.map(i => `
                        <tr>
                            <td><strong>${i.code}</strong></td>
                            <td>${i.name}</td>
                            <td class="num-cell">${i.opening_debit ? i.opening_debit.toFixed(2) : ''}</td>
                            <td class="num-cell">${i.opening_credit ? i.opening_credit.toFixed(2) : ''}</td>
                            <td class="num-cell">${i.turnover_debit ? i.turnover_debit.toFixed(2) : ''}</td>
                            <td class="num-cell">${i.turnover_credit ? i.turnover_credit.toFixed(2) : ''}</td>
                            <td class="num-cell" style="font-weight:bold;">${i.closing_debit ? i.closing_debit.toFixed(2) : ''}</td>
                            <td class="num-cell" style="font-weight:bold;">${i.closing_credit ? i.closing_credit.toFixed(2) : ''}</td>
                        </tr>
                    `).join("")}
                </tbody>
                <tfoot>
                    <tr class="acc-total-row">
                        <td colspan="2">CƏMİ</td>
                        <td class="num-cell">${t.opening_debit.toFixed(2)}</td>
                        <td class="num-cell">${t.opening_credit.toFixed(2)}</td>
                        <td class="num-cell">${t.turnover_debit.toFixed(2)}</td>
                        <td class="num-cell">${t.turnover_credit.toFixed(2)}</td>
                        <td class="num-cell">${t.closing_debit.toFixed(2)}</td>
                        <td class="num-cell">${t.closing_credit.toFixed(2)}</td>
                    </tr>
                </tfoot>
            </table>
        `;
    },

    renderBalanceSheetHtml(rep) {
        const row = (c, n, v) => `<tr><td><strong>${c}</strong></td><td>${n}</td><td class="num-cell">${v.toFixed(2)}</td></tr>`;
        return `
            <div class="acc-summary" style="margin:16px;">
                <div class="acc-card"><div class="acc-label">Cəmi Aktivlər</div><div class="acc-value">${rep.total_assets.toFixed(2)}</div></div>
                <div class="acc-card"><div class="acc-label">Cəmi Öhdəliklər</div><div class="acc-value">${rep.total_liabilities.toFixed(2)}</div></div>
                <div class="acc-card"><div class="acc-label">Cəmi Kapital</div><div class="acc-value">${rep.total_equity.toFixed(2)}</div></div>
            </div>
            <div style="padding:0 16px 16px;">
                <div class="acc-section-title">Aktivlər</div>
                <table class="onec-table">
                    <thead><tr><th>Hesab</th><th>Ad</th><th class="num-cell">Məbləğ (AZN)</th></tr></thead>
                    <tbody>
                        ${rep.assets.map(a => row(a.code, a.name, a.amount)).join("")}
                        <tr class="acc-total-row"><td colspan="2">Cəmi aktivlər</td><td class="num-cell">${rep.total_assets.toFixed(2)}</td></tr>
                    </tbody>
                </table>
                <div class="acc-section-title">Öhdəliklər</div>
                <table class="onec-table">
                    <thead><tr><th>Hesab</th><th>Ad</th><th class="num-cell">Məbləğ (AZN)</th></tr></thead>
                    <tbody>
                        ${rep.liabilities.map(a => row(a.code, a.name, a.amount)).join("")}
                        <tr class="acc-total-row"><td colspan="2">Cəmi öhdəliklər</td><td class="num-cell">${rep.total_liabilities.toFixed(2)}</td></tr>
                    </tbody>
                </table>
                <div class="acc-section-title">Kapital</div>
                <table class="onec-table">
                    <thead><tr><th>Hesab</th><th>Ad</th><th class="num-cell">Məbləğ (AZN)</th></tr></thead>
                    <tbody>
                        ${rep.equity.map(a => row(a.code, a.name, a.amount)).join("")}
                        <tr class="acc-total-row"><td colspan="2">Cəmi kapital</td><td class="num-cell">${rep.total_equity.toFixed(2)}</td></tr>
                    </tbody>
                </table>
            </div>
        `;
    },

    renderIncomeStatementHtml(rep) {
        const line = (l, v, cls = "") => `
            <tr class="${cls}">
                <td>${l}</td>
                <td class="num-cell">${v.toFixed(2)}</td>
            </tr>`;
        return `
            <div style="padding:16px; max-width:640px;">
                <table class="onec-table">
                    <tbody>
                        ${line("Satış gəliri", rep.revenue)}
                        ${line("Satılan malın maya dəyəri", rep.cogs)}
                        ${line("ÜMUMİ MƏNFƏƏT", rep.gross_profit, "acc-total-row")}
                        ${line("Əməliyyat xərcləri", rep.expenses)}
                        ${line("Digər gəlir / xərc (net)", rep.other_net)}
                        ${line("Vergidən əvvəlki mənfəət", rep.profit_before_tax, "acc-total-row")}
                        ${line("Mənfəət vergisi (20% təxmini)", rep.tax)}
                        ${line("XALİS MƏNFƏƏT", rep.net_profit, "acc-total-row")}
                    </tbody>
                </table>
            </div>
        `;
    },

    renderJournalHtml(items) {
        if (!items || items.length === 0) {
            return `<div style="padding:30px; text-align:center; color:#888;">Yevmiyyə qeydi yoxdur.</div>`;
        }
        return `
            <table class="onec-table">
                <thead>
                    <tr><th>Tarix</th><th>Hesab</th><th>İzah</th><th class="num-cell">Debet</th><th class="num-cell">Kredit</th></tr>
                </thead>
                <tbody>
                    ${items.map(i => `
                        <tr>
                            <td>${(i.entry_date || "").split(" ")[0]}</td>
                            <td><strong>${i.account_code}</strong></td>
                            <td>${i.description || ''}</td>
                            <td class="num-cell">${i.debit ? i.debit.toFixed(2) : ''}</td>
                            <td class="num-cell">${i.credit ? i.credit.toFixed(2) : ''}</td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>
        `;
    },

    renderLedgerHtml(rep) {
        const acc = rep.account || {};
        const items = rep.items || [];
        return `
            <div class="acc-summary" style="margin:16px;">
                <div class="acc-card">
                    <div class="acc-label">Hesab</div>
                    <div class="acc-value">${acc.code} — ${acc.name}</div>
                </div>
                <div class="acc-card ${rep.closing_balance >= 0 ? 'positive' : 'negative'}">
                    <div class="acc-label">Son qalıq</div>
                    <div class="acc-value">${rep.closing_balance.toFixed(2)}</div>
                </div>
            </div>
            <table class="onec-table">
                <thead>
                    <tr><th>Tarix</th><th>İzah</th><th>Sənəd</th><th class="num-cell">Debet</th><th class="num-cell">Kredit</th><th class="num-cell">Qalıq</th></tr>
                </thead>
                <tbody>
                    ${items.map(i => `
                        <tr>
                            <td>${(i.date || "").split(" ")[0]}</td>
                            <td>${i.description || ''}</td>
                            <td>${i.recorder_number || (i.recorder_type === 'Manual' ? 'Əl ilə' : '')}</td>
                            <td class="num-cell">${i.debit ? i.debit.toFixed(2) : ''}</td>
                            <td class="num-cell">${i.credit ? i.credit.toFixed(2) : ''}</td>
                            <td class="num-cell" style="font-weight:bold;">${i.balance.toFixed(2)}</td>
                        </tr>
                    `).join("") || '<tr><td colspan="6" style="text-align:center; padding:20px;">Qeyd yoxdur</td></tr>'}
                </tbody>
            </table>
        `;
    },

    // --- Əl ilə yevmiyyə ---
    async openJournalModal() {
        const modal = document.getElementById("journalModalBackdrop");
        const body = document.getElementById("journalModalBody");
        let accounts = [];
        try {
            const res = await fetch("/api/accounting/chart").then(r => r.json());
            accounts = res.accounts || [];
        } catch (e) {}

        const today = new Date().toISOString().split("T")[0];
        body.innerHTML = `
            <div class="form-group" style="margin-bottom:12px;">
                <label>Tarix:</label>
                <input type="date" id="jDate" class="form-control" value="${today}">
            </div>
            <div class="form-group" style="margin-bottom:12px;">
                <label>İzah:</label>
                <input type="text" id="jDesc" class="form-control" placeholder="Əməliyyatın təsviri">
            </div>
            <div class="table-responsive">
                <table class="onec-table" id="journalLinesTable">
                    <thead><tr><th>Hesab</th><th class="num-cell">Debet</th><th class="num-cell">Kredit</th><th style="width:40px;"></th></tr></thead>
                    <tbody id="journalLinesTbody"></tbody>
                </table>
            </div>
            <div style="margin-top:10px;">
                <button class="btn btn-secondary" onclick="App.addJournalLine()">➕ Sətir əlavə et</button>
            </div>
        `;
        window._accounts = accounts;
        this.addJournalLine();
        this.addJournalLine();
        modal.style.display = "flex";

        document.getElementById("btnSaveJournal").onclick = () => this.saveManualJournal();
    },

    addJournalLine() {
        const tbody = document.getElementById("journalLinesTbody");
        if (!tbody) return;
        const opts = (window._accounts || []).map(a => `<option value="${a.code}">${a.code} — ${a.name}</option>`).join("");
        tbody.insertAdjacentHTML("beforeend", `
            <tr>
                <td><select class="form-control j-account">${opts}</select></td>
                <td><input type="number" step="0.01" class="form-control j-debit num-cell" value="0"></td>
                <td><input type="number" step="0.01" class="form-control j-credit num-cell" value="0"></td>
                <td style="text-align:center;"><button class="btn btn-danger" style="padding:2px 8px;" onclick="this.closest('tr').remove()">✕</button></td>
            </tr>
        `);
    },

    async saveManualJournal() {
        const lines = [];
        document.querySelectorAll("#journalLinesTbody tr").forEach(tr => {
            const account = tr.querySelector(".j-account")?.value;
            const debit = parseFloat(tr.querySelector(".j-debit")?.value || 0);
            const credit = parseFloat(tr.querySelector(".j-credit")?.value || 0);
            if (account && (debit || credit)) {
                lines.push({ account, debit, credit });
            }
        });
        if (!lines.length) return alert("Ən azı bir sətir daxil edin!");

        const payload = {
            date: document.getElementById("jDate")?.value || "",
            description: document.getElementById("jDesc")?.value || "Əl ilə yevmiyyə",
            lines
        };
        try {
            const res = await fetch("/api/accounting/journal", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload)
            }).then(r => r.json());
            if (!res.success) throw new Error(res.error);
            this.closeJournalModal();
            this.generateAccounting();
        } catch (e) {
            alert("Yevmiyyə saxlanarkən xəta: " + e.message);
        }
    },

    closeJournalModal() {
        document.getElementById("journalModalBackdrop").style.display = "none";
    },

    // ====================================================================
    // DEMO BAZA SIFIRLANMASI / YÜKLƏNMƏSİ
    // ====================================================================
    async seedDemo() {
        if (!confirm("Nümunə demo bazasını yenidən yükləmək istəyirsiniz?")) return;
        try {
            const res = await fetch("/api/demo/seed", { method: "POST" }).then(r => r.json());
            alert(res.message || "Demo baza hazırdır!");
            await this.loadCommonCatalogs();
            this.renderSubsystem(this.currentSubsystem);
        } catch (e) {
            alert("Demo yükləmə xətası: " + e.message);
        }
    }
};

window.addEventListener("DOMContentLoaded", () => App.init());
