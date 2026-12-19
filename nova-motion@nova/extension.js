// Cinnamon owns map/minimize transitions, stacking, input and completion.
// Apply only temporary visual offsets to the existing compositor actors.
const {Clutter, Meta, GLib} = imports.gi;
const Main = imports.ui.main;
const hooks = [];
const active = new Map();
let drag = null;

function init() {}

function listen(object, signal, fn) {
    hooks.push([object, object.connect_after(signal, fn)]);
}

function eligible(actor) {
    const win = actor && actor.meta_window;
    return win && !win.is_fullscreen() && !win.is_skip_taskbar() &&
        win.get_window_type() === Meta.WindowType.NORMAL &&
        Main.animations_enabled && global.settings.get_boolean('desktop-effects');
}

function stop(actor, dying = false) {
    const state = active.get(actor);
    if (!state) return;
    active.delete(actor);
    if (drag === state) drag = null;
    if (state.timer) GLib.source_remove(state.timer);
    if (state.move) state.win.disconnect(state.move);
    if (dying) return;
    actor.disconnect(state.destroy);
    if (state.frame) actor.disconnect(state.frame);
    if (state.blur) actor.remove_effect(state.blur);
    if (state.offset) {
        actor.translation_x = state.x;
        actor.translation_y = state.y;
    }
}

function begin(actor) {
    stop(actor);
    const state = {actor, win: actor.meta_window, x: actor.translation_x, y: actor.translation_y};
    state.destroy = actor.connect('destroy', () => stop(actor, true));
    active.set(actor, state);
    return state;
}

function mapped(wm, actor) {
    if (!eligible(actor) || !actor.get_transition('opacity') ||
        actor.width * actor.height > 4200000 || !Clutter.BlurEffect) return;
    const state = begin(actor);
    state.blur = new Clutter.BlurEffect();
    actor.add_effect_with_name('nova-focus', state.blur);
    state.timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 85, () => {
        state.timer = 0;
        stop(actor);
        return GLib.SOURCE_REMOVE;
    });
}

function fly(wm, actor) {
    stop(actor);
    if (!eligible(actor)) return;
    const transition = actor.get_transition('scale-x');
    const [ok, icon] = actor.meta_window.get_icon_geometry();
    if (!ok || !transition || icon.width <= 0 || icon.height <= 0) return;
    const state = begin(actor);
    state.offset = true;
    const lift = Math.min(84, actor.height * .12);
    const bend = Math.max(-45, Math.min(45, (icon.x - actor.x) * .05));
    // Follow the native scale instead of starting another animation clock.
    const frame = actor.connect('notify::scale-x', () => {
        if (active.get(actor) !== state) return;
        const arc = Math.sin(Math.PI * Math.min(1, Math.max(0, actor.scale_x)));
        actor.translation_y = state.y - lift * arc;
        actor.translation_x = state.x + bend * arc;
    });
    state.frame = frame;
    transition.connect('stopped', () => {
        if (active.get(actor) === state) stop(actor);
    });
}

function grab(...args) {
    // Muffin versions differ in whether the display is also a signal parameter.
    const [win, op] = args.slice(-2);
    if (drag) stop(drag.actor);
    if (!win || op !== Meta.GrabOp.MOVING) return;
    const actor = win.get_compositor_private();
    if (!eligible(actor)) return;
    const s = drag = begin(actor);
    s.offset = true;
    let last = win.get_frame_rect();
    let dx = 0, dy = 0, vx = 0, vy = 0;
    const clamp = v => Math.max(-12, Math.min(12, v));
    s.move = win.connect('position-changed', () => {
        const rect = win.get_frame_rect();
        dx = clamp(dx + (last.x - rect.x) * .32);
        dy = clamp(dy + (last.y - rect.y) * .32);
        last = rect;
        if (s.timer) return;
        let tick = GLib.get_monotonic_time();
        s.timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 16, () => {
            const now = GLib.get_monotonic_time();
            const dt = Math.min(.032, (now - tick) / 1e6);
            tick = now;
            // Damped spring integrated in small steps, bounded even after a stall.
            for (let i = 0; i < 4; i++) {
                vx -= (870 * dx + 39 * vx) * dt / 4;
                vy -= (870 * dy + 39 * vy) * dt / 4;
                dx += vx * dt / 4;
                dy += vy * dt / 4;
            }
            actor.translation_x = s.x + dx;
            actor.translation_y = s.y + dy;
            if (Math.abs(dx)+Math.abs(dy)<.12 && Math.abs(vx)+Math.abs(vy)<5) {
                actor.translation_x = s.x;
                actor.translation_y = s.y;
                dx = dy = vx = vy = s.timer = 0;
                if (!s.move) stop(actor);
                return GLib.SOURCE_REMOVE;
            }
            return GLib.SOURCE_CONTINUE;
        });
    });
}

function release() {
    if (!drag) return;
    const s = drag;
    drag = null;
    s.win.disconnect(s.move);
    s.move = 0;
    if (!s.timer) stop(s.actor);
}

function enable() {
    listen(global.window_manager, 'map', mapped);
    listen(global.window_manager, 'minimize', fly);
    listen(global.window_manager, 'unminimize', fly);
    listen(global.display, 'grab-op-begin', grab);
    listen(global.display, 'grab-op-end', release);
}

function disable() {
    for (const [object, id] of hooks.splice(0)) object.disconnect(id);
    for (const actor of Array.from(active.keys())) stop(actor);
}
