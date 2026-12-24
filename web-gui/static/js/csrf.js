// CSRF-Token in alle POST-Formulare injizieren (hidden field)
        (function () {
            const token = document.querySelector('meta[name="csrf-token"]')?.content;
            if (!token) return;
            document.querySelectorAll('form[method="post"], form[method="POST"]').forEach((f) => {
                if (!f.querySelector('input[name="_csrf"]')) {
                    const i = document.createElement('input');
                    i.type = 'hidden'; i.name = '_csrf'; i.value = token;
                    f.appendChild(i);
                }
            });
        })();
