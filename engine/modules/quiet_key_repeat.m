// Only silence AppKit's unhandled key repeat after the responder chain has
// had its chance. Leave text editing, game input and the initial beep intact.
#import <AppKit/AppKit.h>
#import <objc/runtime.h>

static BOOL quietRepeat(SEL action, NSEvent *event) {
    return action == @selector(keyDown:) && event.type == NSEventTypeKeyDown && event.isARepeat;
}

static void (*originalNoResponder)(id, SEL, SEL);

static void handleUnhandledEvent(id self, SEL cmd, SEL action) {
    if (!quietRepeat(action, NSApp.currentEvent))
        originalNoResponder(self, cmd, action);
}

__attribute__((constructor))
static void init_quiet_key_repeat(void) {
    Method method = class_getInstanceMethod([NSResponder class], @selector(noResponderFor:));
    if (method)
        originalNoResponder = (void *)method_setImplementation(method, (IMP)handleUnhandledEvent);
}
