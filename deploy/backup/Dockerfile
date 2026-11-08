FROM postgres:16-alpine
RUN apk add --no-cache age tzdata
COPY backup.sh /backup.sh
COPY loop.sh /loop.sh
RUN chmod +x /backup.sh /loop.sh
CMD ["/loop.sh"]
