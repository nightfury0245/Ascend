FROM postgres:16-alpine
RUN apk add --no-cache age tzdata
COPY backup.sh /backup.sh
COPY loop.sh /loop.sh
RUN sed -i 's/\r$//' /backup.sh /loop.sh && chmod +x /backup.sh /loop.sh
CMD ["/loop.sh"]
