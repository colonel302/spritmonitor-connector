ARG BUILD_FROM=python:3.12-alpine
FROM ${BUILD_FROM}

# Keine externen Python-Abhaengigkeiten: main.py nutzt nur die Standardbibliothek.
COPY main.py /app/main.py
COPY run.sh /run.sh
RUN chmod a+x /run.sh && sed -i 's/\r$//' /run.sh

# .config-Ordner + Vorlage fuer secrets.json anlegen (beim Image-Build).
# Der Nutzer kopiert secrets.example.json zu secrets.json und traegt
# seine Token ein. Die echte secrets.json liegt NIE im Repo.
RUN mkdir -p /data/.config \
    && printf '{\n  "sm_bearer_token": "DEIN_BEARER_TOKEN_HIER",\n  "sm_app_token": "190e3b1080a39777f369a4e9875df3d7"\n}\n' > /data/.config/secrets.example.json

CMD [ "/run.sh" ]