# MediaMTX runner image: pinned upstream binary on pinned Alpine so the
# container has busybox wget for healthchecks and envsubst for config templating
# (MediaMTX v1.22 no longer expands ${VARS} inside mediamtx.yml itself).
FROM bluenviron/mediamtx:1.22.1@sha256:6f34ff2cb70de9822abf090b51e9a99cebf90f763b764e2364931df9cc27219a AS bin
FROM alpine:3.20@sha256:d9e853e87e55526f6b2917df91a2115c36dd7c696a35be12163d44e6e2a4b6bc
RUN apk add --no-cache gettext
COPY --from=bin /mediamtx /mediamtx
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
EXPOSE 8554 8888 8889 8189 9996 9997 9998
ENTRYPOINT ["/entrypoint.sh"]
