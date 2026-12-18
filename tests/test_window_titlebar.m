// Compile with -framework AppKit, also with -DMOD_WINDOW_HIDE_TITLEBAR=1.
// Run with CFFIXED_USER_HOME set to a temporary directory.
#include "../engine/modules/mod_window.m"
#include <assert.h>

static NSWindow *makeWindow(Class cls) {
    return [[cls alloc] initWithContentRect:NSMakeRect(0, 0, 640, 420)
        styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskResizable
        backing:NSBackingStoreBuffered defer:NO];
}

int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        NSWindowStyleMask overlay = NSWindowStyleMaskFullSizeContentView;
        NSWindow *w = makeWindow([NSWindow class]);
        NSWindow *other = makeWindow([NSWindow class]);
        configure_window_style(w, NSMakeSize(640, 420), YES);
        other.styleMask |= overlay;
        assert(other.styleMask & overlay);
        w.styleMask |= overlay;
#if MOD_WINDOW_HIDE_TITLEBAR
        assert(w.styleMask & overlay);
#else
        assert(!(w.styleMask & overlay));
        assert(NSEqualSizes(w.contentView.bounds.size, w.contentLayoutRect.size));
        assert(w.styleMask & NSWindowStyleMaskResizable);
        w.styleMask &= ~NSWindowStyleMaskResizable;
        w.styleMask |= overlay;
        assert(!(w.styleMask & (overlay | NSWindowStyleMaskResizable)));
        NSWindow *panel = makeWindow([NSPanel class]);
        configure_window_style(panel, NSMakeSize(400, 300), YES);
        panel.styleMask |= overlay;
        assert(panel.styleMask & overlay);
#endif
    }
}
