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

// Decorate Cinnamon's own GPU-backed clones. No extra screenshots, key grabs
// or polling. Each switcher owns one set of ornaments for its lifetime.
const overrides = [];
function wrap(proto, name, make) {
    const original = proto[name];
    if (typeof original !== 'function') return;
    const own = Object.prototype.hasOwnProperty.call(proto, name);
    const replacement = make(original);
    proto[name] = replacement;
    overrides.push(() => {
        if (proto[name] !== replacement) return;
        if (own) proto[name] = original;
        else delete proto[name];
    });
}

function decorate(sw) {
    const {St} = imports.gi;
    const monitor = sw._activeMonitor;
    const preview = sw._previews[sw._currentIndex];
    if (!preview || !sw._windowTitle || !sw._applicationIconBox) return;
    const width = monitor.width, height = monitor.height;
    const unit = Math.min(1.5, Math.max(.8, width / 1920));
    const slot = sw._currentIndex, count = sw._windows.length;
    if (!sw._nova) {
        const add = (style, label=false) => {
            const actor = label ? new St.Label() : new St.Widget();
            actor.set_style(style);
            sw.actor.add_actor(actor);
            return actor;
        };
        const tint = add('background-color: rgba(4,8,27,0.48);');
        tint.set_size(width,height);
        tint.lower_bottom();
        const outline = add('border: 2px solid #76e8ff; border-radius: 12px;');
        const badge = add('color: #dff9ff; font-weight: bold; font-size: 14px; padding: 7px 18px; background-color: rgba(18,23,55,0.94); border: 1px solid #7169bd; border-radius: 18px;', true);
        const rail = add('background-color: #393959; border-radius: 3px;');
        const light = add('background-gradient-direction: horizontal; background-gradient-start: #49edff; background-gradient-end: #ba73ff; border-radius: 3px;');
        sw._nova = {outline, badge, rail, light};
        tint.opacity = 0;
        tint.ease({opacity:255,duration:145,mode:Clutter.AnimationMode.EASE_OUT_QUAD});
    }
    const {outline,badge,rail,light} = sw._nova;
    const w = preview.target_width+12, h = preview.target_height+12;
    outline.set_size(w,h);
    outline.set_position(Math.round((width-w)/2),Math.round((height-h)/2));
    outline.opacity = 0;
    outline.set_pivot_point(.5,.5);
    outline.set_scale(.94,.94);
    outline.ease({opacity:240,scale_x:1,scale_y:1,duration:185,mode:Clutter.AnimationMode.EASE_OUT_CUBIC});
    const app = sw._tracker.get_window_app(sw._windows[slot]);
    badge.text = (app ? app.get_name() : 'NOVA') + '    ·    ' + (slot+1) + ' / ' + count;
    badge.set_position(Math.round((width-badge.get_width())/2),Math.round(height*.115));
    const span = Math.round(300*unit), segment = Math.max(12,Math.round(span/count));
    const x = Math.round((width-span)/2), y = Math.round(height*.793);
    rail.set_position(x,y);
    rail.set_size(span,4);
    light.set_size(segment,4);
    light.y = y;
    if (!light.x) light.x = x;
    light.ease({x:x+Math.round((span-segment)*slot/Math.max(1,count-1)),
                duration:165,mode:Clutter.AnimationMode.EASE_OUT_CUBIC});
    const title = sw._windowTitle;
    title.set_style('max-width: '+Math.round(width*.62/global.ui_scale)+'px; font-size: 15px; font-weight: bold; color: #f4f7ff; padding: 12px 22px; border-radius: 16px; background-color: rgba(13,18,47,0.96); border: 1px solid #7772c9;');
    title.x = Math.round((width+74*global.ui_scale-title.get_width())/2);
    title.y = Math.round(height*.875-title.get_height()/2);
    sw._applicationIconBox.x = title.x-74*global.ui_scale;
    title.translation_y = 9;
    title.ease({translation_y:0,duration:165,mode:Clutter.AnimationMode.EASE_OUT_CUBIC});
}

function installSwitcher() {
    const proto = imports.ui.appSwitcher.coverflowSwitcher.CoverflowSwitcher.prototype;
    wrap(proto,'_setCurrentWindow', original => function(...args) {
        const result = original.apply(this,args);
        if (Main.animations_enabled && global.settings.get_boolean('desktop-effects')) {
            try { decorate(this); } catch (err) { global.logError(err); }
        }
        return result;
    });
    wrap(proto,'_animatePreviewToSide', original => function(actor,index,gravity,x,params) {
        if (params && params.opacity === 255 && global.settings.get_boolean('desktop-effects')) {
            const dist = Math.abs(index-this._currentIndex);
            params = Object.assign({},params,{
                opacity: dist>4 ? 0 : Math.max(75,213-dist*34),
                rotation_angle_y:Math.sign(params.rotation_angle_y)*48,
                duration:Math.min(185,params.duration),
                mode:Clutter.AnimationMode.EASE_OUT_CUBIC
            });
        }
        return original.call(this,actor,index,gravity,x,params);
    });
    wrap(proto,'_animatePreviewToMid', original => function(actor,gravity,duration,params) {
        return original.call(this,actor,gravity,Math.min(duration,185),params);
    });
    wrap(proto,'_hide', original => function(...args) {
        if (this._nova) {
            for (const part of Object.values(this._nova)) part.hide();
            this._nova=null;
        }
        return original.apply(this,args);
    });
}

function enable() {
    try { installSwitcher(); } catch (err) { global.logError(err); }
    listen(global.window_manager, 'map', mapped);
    listen(global.window_manager, 'minimize', fly);
    listen(global.window_manager, 'unminimize', fly);
    listen(global.display, 'grab-op-begin', grab);
    listen(global.display, 'grab-op-end', release);
}

function disable() {
    while (overrides.length) overrides.pop()();
    for (const [object, id] of hooks.splice(0)) object.disconnect(id);
    for (const actor of Array.from(active.keys())) stop(actor);
}
