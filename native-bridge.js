(() => {
  const STORAGE_KEY = "as_cloud_user";
  let currentUser = null;
  try {
    const saved = sessionStorage.getItem(STORAGE_KEY);
    if (saved) currentUser = JSON.parse(saved);
  } catch {}

  const authListeners = new Set();
  function setUser(user) {
    currentUser = user && user.username ? { username: user.username } : null;
    try {
      if (currentUser) sessionStorage.setItem(STORAGE_KEY, JSON.stringify(currentUser));
      else sessionStorage.removeItem(STORAGE_KEY);
    } catch {}
    for (const fn of authListeners) {
      try { fn(currentUser); } catch {}
    }
  }

  function makeFsError(status, message, code) {
    const err = new Error(message || "Filesystem error");
    err.status = status;
    if (code) err.code = code;
    return err;
  }

  async function apiJson(url, opts = {}) {
    const res = await fetch(url, { credentials: "same-origin", ...opts });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data.ok === false) {
      if (res.status === 401) setUser(null);
      throw makeFsError(res.status, data.error || `HTTP ${res.status}`, data.code);
    }
    return data;
  }

  function showLoginModal() {
    return new Promise((resolve, reject) => {
      const overlay = document.createElement("div");
      overlay.style.cssText =
        "position:fixed;inset:0;z-index:99999;background:rgba(0,0,0,0.72);display:flex;align-items:center;justify-content:center;font-family:system-ui,sans-serif;";

      const card = document.createElement("form");
      card.style.cssText =
        "width:340px;max-width:92vw;background:#18181b;color:#f4f4f5;border:1px solid #3f3f46;border-radius:10px;padding:20px;box-shadow:0 20px 50px rgba(0,0,0,0.7);";

      card.innerHTML = `
        <div style="font-size:15px;font-weight:700;margin-bottom:4px;">Sign In — Audicee Cloud</div>
        <div style="font-size:12px;color:#a1a1aa;margin-bottom:14px;">Login dengan akun admin broacee.my.id untuk akses file & Save to Cloud.</div>
        <label style="display:block;font-size:12px;color:#d4d4d8;margin-bottom:4px;">Username</label>
        <input id="as-login-user" type="text" value="admin" autocomplete="username" required
          style="width:100%;box-sizing:border-box;background:#09090b;color:#fff;border:1px solid #3f3f46;border-radius:6px;padding:8px 10px;margin-bottom:10px;font-size:13px;" />
        <label style="display:block;font-size:12px;color:#d4d4d8;margin-bottom:4px;">Password</label>
        <input id="as-login-pass" type="password" autocomplete="current-password" required placeholder="Password server..."
          style="width:100%;box-sizing:border-box;background:#09090b;color:#fff;border:1px solid #3f3f46;border-radius:6px;padding:8px 10px;margin-bottom:10px;font-size:13px;" />
        <div id="as-login-err" style="min-height:18px;font-size:12px;color:#f87171;margin-bottom:10px;"></div>
        <div style="display:flex;justify-content:flex-end;gap:8px;">
          <button type="button" id="as-login-cancel"
            style="background:#27272a;color:#e4e4e7;border:1px solid #3f3f46;border-radius:6px;padding:7px 12px;font-size:12px;cursor:pointer;">Batal</button>
          <button type="submit" id="as-login-submit"
            style="background:#2563eb;color:#fff;border:none;border-radius:6px;padding:7px 14px;font-size:12px;font-weight:600;cursor:pointer;">Sign In</button>
        </div>
      `;

      overlay.appendChild(card);
      document.body.appendChild(overlay);

      const uInp = card.querySelector("#as-login-user");
      const pInp = card.querySelector("#as-login-pass");
      const errBox = card.querySelector("#as-login-err");
      const cancelBtn = card.querySelector("#as-login-cancel");
      const submitBtn = card.querySelector("#as-login-submit");

      setTimeout(() => pInp.focus(), 30);

      const cleanup = () => overlay.remove();
      cancelBtn.addEventListener("click", () => {
        cleanup();
        const abort = new Error("Cancelled");
        abort.name = "AbortError";
        reject(abort);
      });

      card.addEventListener("submit", async (ev) => {
        ev.preventDefault();
        errBox.textContent = "";
        submitBtn.disabled = true;
        submitBtn.textContent = "Memeriksa...";
        try {
          const data = await apiJson("/api/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username: uInp.value.trim(), password: pInp.value }),
          });
          setUser({ username: data.username });
          cleanup();
          resolve(true);
        } catch (err) {
          errBox.textContent = err.message || "Login gagal.";
          submitBtn.disabled = false;
          submitBtn.textContent = "Sign In";
        }
      });
    });
  }

  function parseAcceptExts(acceptStr) {
    if (!acceptStr) return null;
    const exts = acceptStr
      .split(",")
      .map((s) => s.trim().toLowerCase())
      .filter((s) => s.startsWith("."));
    return exts.length ? new Set(exts) : null;
  }

  function formatBytes(n) {
    if (!n) return "";
    if (n < 1024) return n + " B";
    if (n < 1024 * 1024) return (n / 1024).toFixed(1) + " KB";
    return (n / (1024 * 1024)).toFixed(1) + " MB";
  }

  function showCloudPicker({ mode = "file", multiple = true, accept = "" } = {}) {
    return new Promise((resolve, reject) => {
      let curPath = "/";
      let selected = new Set();
      let itemsCache = [];
      const extSet = mode === "file" ? parseAcceptExts(accept) : null;

      const overlay = document.createElement("div");
      overlay.style.cssText =
        "position:fixed;inset:0;z-index:99998;background:rgba(0,0,0,0.72);display:flex;align-items:center;justify-content:center;font-family:system-ui,sans-serif;";

      const box = document.createElement("div");
      box.style.cssText =
        "width:640px;max-width:94vw;height:480px;max-height:88vh;background:#18181b;color:#f4f4f5;border:1px solid #3f3f46;border-radius:10px;display:flex;flex-direction:column;overflow:hidden;box-shadow:0 24px 60px rgba(0,0,0,0.75);";

      box.innerHTML = `
        <div style="padding:12px 16px;border-bottom:1px solid #27272a;display:flex;align-items:center;justify-content:space-between;">
          <strong style="font-size:14px;">${mode === "dir" ? "Pilih Folder Tujuan di Audicee Cloud" : "Buka File dari Audicee Cloud"}</strong>
          <button type="button" id="as-pk-close" style="background:none;border:none;color:#a1a1aa;font-size:18px;cursor:pointer;">&times;</button>
        </div>
        <div style="padding:8px 16px;background:#121215;border-bottom:1px solid #27272a;display:flex;align-items:center;gap:8px;">
          <button type="button" id="as-pk-up" style="background:#27272a;color:#e4e4e7;border:1px solid #3f3f46;border-radius:5px;padding:4px 9px;font-size:12px;cursor:pointer;">&uarr; Up</button>
          <div id="as-pk-path" style="flex:1;font-family:monospace;font-size:12px;color:#93c5fd;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">/</div>
          ${mode === "dir" ? '<button type="button" id="as-pk-mkdir" style="background:#27272a;color:#e4e4e7;border:1px solid #3f3f46;border-radius:5px;padding:4px 9px;font-size:12px;cursor:pointer;">+ Folder Baru</button>' : ""}
        </div>
        <div id="as-pk-list" style="flex:1;overflow:auto;padding:6px 8px;"></div>
        <div style="padding:10px 16px;border-top:1px solid #27272a;display:flex;align-items:center;justify-content:space-between;background:#121215;">
          <span id="as-pk-status" style="font-size:12px;color:#a1a1aa;"></span>
          <div style="display:flex;gap:8px;">
            <button type="button" id="as-pk-cancel" style="background:#27272a;color:#e4e4e7;border:1px solid #3f3f46;border-radius:6px;padding:6px 12px;font-size:12px;cursor:pointer;">Batal</button>
            <button type="button" id="as-pk-ok" style="background:#2563eb;color:#fff;border:none;border-radius:6px;padding:6px 14px;font-size:12px;font-weight:600;cursor:pointer;">${mode === "dir" ? "Pilih Folder Ini" : "Buka"}</button>
          </div>
        </div>
      `;

      overlay.appendChild(box);
      document.body.appendChild(overlay);

      const pathEl = box.querySelector("#as-pk-path");
      const listEl = box.querySelector("#as-pk-list");
      const statusEl = box.querySelector("#as-pk-status");
      const upBtn = box.querySelector("#as-pk-up");
      const okBtn = box.querySelector("#as-pk-ok");
      const cancelBtn = box.querySelector("#as-pk-cancel");
      const closeBtn = box.querySelector("#as-pk-close");
      const mkdirBtn = box.querySelector("#as-pk-mkdir");

      const finishCancel = () => {
        overlay.remove();
        const err = new Error("Cancelled");
        err.name = "AbortError";
        reject(err);
      };
      cancelBtn.addEventListener("click", finishCancel);
      closeBtn.addEventListener("click", finishCancel);

      function updateFooter() {
        if (mode === "dir") {
          statusEl.textContent = curPath === "/" ? "Masuk ke salah satu folder mount dulu" : `Folder: ${curPath}`;
          okBtn.disabled = curPath === "/";
        } else {
          statusEl.textContent = selected.size ? `${selected.size} file dipilih` : "Klik file untuk memilih (double-click folder untuk masuk)";
          okBtn.disabled = selected.size === 0;
        }
      }

      async function loadDir(targetPath) {
        curPath = targetPath;
        pathEl.textContent = curPath;
        upBtn.disabled = curPath === "/";
        selected.clear();
        updateFooter();
        listEl.innerHTML = "<div style='padding:16px;color:#a1a1aa;font-size:12px;'>Memuat isi folder...</div>";
        try {
          const data = await apiJson(`/api/fs/readdir?path=${encodeURIComponent(curPath)}`);
          itemsCache = (data.items || []).filter((it) => {
            if (it.is_dir) return true;
            if (mode === "dir") return false;
            if (!extSet) return true;
            const m = /\.[a-z0-9]+$/i.exec(it.name);
            return m && extSet.has(m[0].toLowerCase());
          });

          if (!itemsCache.length) {
            listEl.innerHTML = "<div style='padding:16px;color:#a1a1aa;font-size:12px;'>Folder kosong (atau tidak ada file yang cocok).</div>";
            return;
          }

          listEl.innerHTML = "";
          for (const it of itemsCache) {
            const row = document.createElement("div");
            row.style.cssText =
              "display:flex;align-items:center;justify-content:space-between;padding:7px 10px;border-radius:6px;cursor:pointer;font-size:13px;user-select:none;";
            const icon = it.is_dir ? "&#128193;" : "&#127925;";
            row.innerHTML = `
              <div style="display:flex;align-items:center;gap:8px;overflow:hidden;">
                <span>${icon}</span>
                <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${it.name}</span>
              </div>
              <span style="font-size:11px;color:#a1a1aa;margin-left:12px;">${it.is_dir ? "Folder" : formatBytes(it.size)}</span>
            `;

            const renderSel = () => {
              row.style.background = selected.has(it.path) ? "#1d4ed8" : "transparent";
            };

            row.addEventListener("mouseenter", () => {
              if (!selected.has(it.path)) row.style.background = "#27272a";
            });
            row.addEventListener("mouseleave", renderSel);

            row.addEventListener("click", () => {
              if (it.is_dir) {
                loadDir(it.path);
                return;
              }
              if (!multiple) selected.clear();
              if (selected.has(it.path)) selected.delete(it.path);
              else selected.add(it.path);
              for (const child of listEl.children) child.style.background = "transparent";
              if (selected.has(it.path)) row.style.background = "#1d4ed8";
              updateFooter();
            });

            row.addEventListener("dblclick", () => {
              if (it.is_dir) {
                loadDir(it.path);
              } else {
                selected.clear();
                selected.add(it.path);
                okBtn.click();
              }
            });

            listEl.appendChild(row);
          }
        } catch (err) {
          listEl.innerHTML = `<div style='padding:16px;color:#f87171;font-size:12px;'>${err.message}</div>`;
        }
      }

      upBtn.addEventListener("click", () => {
        if (curPath === "/") return;
        const idx = curPath.lastIndexOf("/");
        loadDir(idx <= 0 ? "/" : curPath.slice(0, idx));
      });

      if (mkdirBtn) {
        mkdirBtn.addEventListener("click", async () => {
          if (curPath === "/") return alert("Masuk ke dalam /gdrive, /bfm, atau /admin terlebih dahulu.");
          const name = prompt("Nama folder baru:");
          if (!name || !name.trim()) return;
          const clean = name.trim().replace(/[\\/]+/g, "_");
          const marker = `${curPath.replace(/\/+$/, "")}/${clean}/.keep`;
          try {
            await fetch(`/api/fs/write?path=${encodeURIComponent(marker)}`, {
              method: "POST",
              credentials: "same-origin",
              body: "",
            });
            await loadDir(curPath);
          } catch (err) {
            alert("Gagal membuat folder: " + err.message);
          }
        });
      }

      okBtn.addEventListener("click", () => {
        overlay.remove();
        if (mode === "dir") {
          const name = curPath.split("/").pop() || "/";
          resolve({ name, path: curPath, is_dir: true, isDir: true });
          return;
        }
        const picked = itemsCache
          .filter((it) => selected.has(it.path))
          .map((it) => ({
            ...it,
            read: () => window.puter.fs.read(it.path),
          }));
        resolve(multiple ? picked : picked[0]);
      });

      loadDir("/");
    });
  }

  window.puter = {
    env: "web",
    auth: {
      isSignedIn() {
        return !!currentUser;
      },
      async signIn() {
        if (currentUser) return true;
        return showLoginModal();
      },
      async signOut() {
        await fetch("/api/auth/logout", { method: "POST", credentials: "same-origin" }).catch(() => {});
        setUser(null);
      },
      async getUser() {
        if (currentUser) return currentUser;
        try {
          const me = await apiJson("/api/auth/me");
          if (me.signedIn) {
            setUser({ username: me.username });
            return currentUser;
          }
        } catch {}
        return null;
      },
    },
    fs: {
      async readdir(path) {
        const data = await apiJson(`/api/fs/readdir?path=${encodeURIComponent(path || "/")}`);
        return data.items || [];
      },
      async stat(path) {
        const data = await apiJson(`/api/fs/stat?path=${encodeURIComponent(path || "/")}`);
        return data.item;
      },
      async read(path, opts) {
        const params = new URLSearchParams({ path: path || "" });
        if (opts && opts.offset != null) params.set("offset", String(opts.offset));
        if (opts && opts.byte_count != null) params.set("byte_count", String(opts.byte_count));
        const res = await fetch(`/api/fs/read?${params.toString()}`, { credentials: "same-origin" });
        if (!res.ok) {
          if (res.status === 401) setUser(null);
          throw makeFsError(res.status, `Gagal membaca file (${res.status})`, res.status === 404 ? "subject_does_not_exist" : undefined);
        }
        return res.blob();
      },
      async write(path, data, opts = {}) {
        const params = new URLSearchParams({
          path: path || "",
          overwrite: opts.overwrite === false ? "0" : "1",
          createMissingParents: opts.createMissingParents === false ? "0" : "1",
        });
        const res = await fetch(`/api/fs/write?${params.toString()}`, {
          method: "POST",
          credentials: "same-origin",
          body: data,
        });
        const out = await res.json().catch(() => ({}));
        if (!res.ok || out.ok === false) {
          if (res.status === 401) setUser(null);
          throw makeFsError(res.status, out.error || `Gagal menyimpan (${res.status})`);
        }
        return out.item;
      },
      async getReadURL(path) {
        return `/api/fs/read?path=${encodeURIComponent(path || "")}`;
      },
    },
    ui: {
      async showOpenFilePicker(opts = {}) {
        if (!currentUser) await showLoginModal();
        return showCloudPicker({ mode: "file", multiple: opts.multiple !== false, accept: opts.accept || "" });
      },
      async showDirectoryPicker() {
        if (!currentUser) await showLoginModal();
        return showCloudPicker({ mode: "dir", multiple: false });
      },
    },
  };

  // Verify server cookie on startup and keep UI synced
  fetch("/api/auth/me", { credentials: "same-origin" })
    .then((r) => r.json())
    .then((me) => {
      if (me && me.signedIn) setUser({ username: me.username });
      else setUser(null);
    })
    .catch(() => {});

  async function loadSessionArchive(sessionName) {
    if (!currentUser) await showLoginModal();
    const clean = sessionName.replace(/\.zip$/i, "");
    const url = `/api/sessions/${encodeURIComponent(clean)}.zip?t=${Date.now()}`;
    const resp = await fetch(url, { credentials: "same-origin" });
    if (!resp.ok) {
      if (resp.status === 401) setUser(null);
      throw new Error(`Session "${clean}" tidak ditemukan (${resp.status})`);
    }
    const blob = await resp.blob();
    const file = new File([blob], `${clean}.zip`, { type: "application/zip" });
    const dt = new DataTransfer();
    dt.items.add(file);
    window.dispatchEvent(new DragEvent("drop", { bubbles: true, cancelable: true, dataTransfer: dt }));
  }

  function mountCloudToolbar() {
    const wrap = document.createElement("div");
    wrap.style.cssText =
      "position:fixed;right:12px;bottom:28px;z-index:9990;font-family:system-ui,sans-serif;font-size:12px;display:flex;gap:6px;align-items:center;";

    const btn = document.createElement("button");
    btn.type = "button";
    btn.style.cssText =
      "background:#1e293b;color:#e2e8f0;border:1px solid #334155;border-radius:6px;padding:5px 10px;cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,0.4);";

    const localSaveBtn = document.createElement("button");
    localSaveBtn.type = "button";
    localSaveBtn.textContent = "Save to Local (.zip)";
    localSaveBtn.title = "Download proyek multitrack ke komputer lokal tanpa mengubah file di VPS";
    localSaveBtn.style.cssText =
      "background:#0f172a;color:#93c5fd;border:1px solid #334155;border-radius:6px;padding:5px 10px;cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,0.4);";

    const menu = document.createElement("div");
    menu.hidden = true;
    menu.style.cssText =
      "position:absolute;right:0;bottom:34px;min-width:270px;max-height:360px;overflow:auto;background:#0f172a;color:#f8fafc;border:1px solid #334155;border-radius:8px;padding:6px;box-shadow:0 8px 24px rgba(0,0,0,0.55);";

    function syncLabel() {
      btn.textContent = currentUser ? `Audicee Cloud (${currentUser.username})` : "Login Audicee Cloud";
      localSaveBtn.hidden = !currentUser;
    }
    syncLabel();
    authListeners.add(syncLabel);

    localSaveBtn.addEventListener("click", () => {
      const origIsSignedIn = window.puter.auth.isSignedIn;
      window.puter.auth.isSignedIn = () => false;
      try {
        window.dispatchEvent(
          new KeyboardEvent("keydown", {
            key: "s",
            code: "KeyS",
            ctrlKey: true,
            metaKey: navigator.platform.includes("Mac"),
            bubbles: true,
            cancelable: true,
          })
        );
      } finally {
        setTimeout(() => {
          window.puter.auth.isSignedIn = origIsSignedIn;
        }, 300);
      }
    });

    async function refreshMenu() {
      menu.innerHTML = "<div style='padding:6px 8px;color:#94a3b8;'>Memuat daftar session VPS...</div>";
      try {
        const data = await apiJson(`/api/sessions?t=${Date.now()}`);
        const list = data.sessions || [];
        menu.innerHTML = "";

        const hdr = document.createElement("div");
        hdr.style.cssText =
          "display:flex;justify-content:space-between;align-items:center;padding:4px 6px 6px;margin-bottom:4px;border-bottom:1px solid #1e293b;";
        hdr.innerHTML = "<span style='font-size:11px;color:#94a3b8;'>Session di VPS</span>";

        const upBtn = document.createElement("button");
        upBtn.type = "button";
        upBtn.textContent = "+ Upload .zip";
        upBtn.style.cssText =
          "background:#2563eb;color:#fff;border:none;border-radius:4px;padding:3px 8px;font-size:11px;cursor:pointer;";
        upBtn.addEventListener("click", () => {
          const inp = document.createElement("input");
          inp.type = "file";
          inp.accept = ".zip";
          inp.onchange = async () => {
            const f = inp.files?.[0];
            if (!f) return;
            upBtn.disabled = true;
            upBtn.textContent = "Uploading...";
            try {
              await apiJson(`/api/sessions/upload?name=${encodeURIComponent(f.name)}`, {
                method: "POST",
                body: f,
              });
              await refreshMenu();
            } catch (err) {
              alert("Gagal upload: " + err.message);
            } finally {
              upBtn.disabled = false;
              upBtn.textContent = "+ Upload .zip";
            }
          };
          inp.click();
        });
        hdr.appendChild(upBtn);
        menu.appendChild(hdr);

        if (!list.length) {
          const empty = document.createElement("div");
          empty.style.cssText = "padding:8px;color:#94a3b8;";
          empty.textContent = "Belum ada session di VPS.";
          menu.appendChild(empty);
          return;
        }

        for (const item of list) {
          const row = document.createElement("button");
          row.type = "button";
          row.style.cssText =
            "display:block;width:100%;text-align:left;background:transparent;color:#f1f5f9;border:none;border-radius:5px;padding:6px 8px;cursor:pointer;";
          row.innerHTML = `<div style="font-weight:600;">${item.name}</div><div style="font-size:11px;color:#94a3b8;">${item.tracks ?? "?"} track · ${item.duration_s ?? "?"}s</div>`;
          row.addEventListener("mouseenter", () => (row.style.background = "#1e293b"));
          row.addEventListener("mouseleave", () => (row.style.background = "transparent"));
          row.addEventListener("click", async () => {
            menu.hidden = true;
            try {
              await loadSessionArchive(item.name);
              const u = new URL(window.location.href);
              u.searchParams.set("session", item.name);
              window.history.replaceState({}, "", u.toString());
            } catch (err) {
              alert(err.message);
            }
          });
          menu.appendChild(row);
        }
      } catch (err) {
        menu.innerHTML = `<div style='padding:8px;color:#fca5a5;'>${err.message}</div>`;
      }
    }

    btn.addEventListener("click", async () => {
      if (!currentUser) {
        try {
          await showLoginModal();
        } catch {
          return;
        }
      }
      menu.hidden = !menu.hidden;
      if (!menu.hidden) await refreshMenu();
    });

    document.addEventListener("click", (ev) => {
      if (!wrap.contains(ev.target)) menu.hidden = true;
    });

    wrap.append(menu, localSaveBtn, btn);
    document.body.appendChild(wrap);
  }

  window.addEventListener("load", async () => {
    setTimeout(mountCloudToolbar, 300);
    const params = new URLSearchParams(window.location.search);
    const sessionParam = params.get("session");
    if (sessionParam) {
      try {
        await loadSessionArchive(sessionParam);
      } catch (err) {
        console.warn("[native-bridge] Auto-load session:", err.message);
      }
    }
  });
})();
