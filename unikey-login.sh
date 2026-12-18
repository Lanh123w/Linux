#!/bin/sh
# Let Cinnamon and the delayed IBus daemon finish restoring the session.
[ "${NOVA_LOGIN:-}" = 1 ] && exit 0
sleep 6
gsettings set org.freedesktop.ibus.general use-system-keyboard-layout true
gsettings set org.freedesktop.ibus.general use-global-engine true
for attempt in $(seq 1 15); do
    if timeout 2 ibus engine Unikey; then
        sleep 2
        [ "$(timeout 2 ibus engine)" = Unikey ] && exit 0
    fi
    sleep 1
done
exit 1
