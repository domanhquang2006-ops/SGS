FROM odoo:19.0-20261215

COPY odoo_addons /mnt/extra-addons
COPY --chmod=755 deploy/start.sh /usr/local/bin/sgs-start
COPY --chmod=644 deploy/setup.py /usr/local/share/sgs-setup.py

USER root
RUN sed -i 's/\r$//' /usr/local/bin/sgs-start
USER odoo

ENTRYPOINT ["/usr/local/bin/sgs-start"]
CMD ["web"]
