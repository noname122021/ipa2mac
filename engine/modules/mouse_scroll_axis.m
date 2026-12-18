// For games that consume only X from the mouse scroll callback.
#import <GameController/GameController.h>
#import <objc/runtime.h>

typedef GCControllerDirectionPadValueChangedHandler ScrollHandler;
static void forwardScroll(ScrollHandler handler, GCControllerDirectionPad *pad, float x, float y) {
    handler(pad, x == 0 ? y : x, y);
}

static void (*originalSetter)(GCDeviceCursor *, SEL, ScrollHandler);

static void setScrollHandler(GCDeviceCursor *cursor, SEL cmd, ScrollHandler handler) {
    if (!handler || ![cursor.aliases containsObject:@"Scroll"]) {
        originalSetter(cursor, cmd, handler);
        return;
    }
    originalSetter(cursor, cmd, ^(GCControllerDirectionPad *pad, float x, float y) {
        forwardScroll(handler, pad, x, y);
    });
}

__attribute__((constructor))
static void init_mouse_scroll_axis(void) {
    Class cls = [GCDeviceCursor class];
    SEL setter = @selector(setValueChangedHandler:);
    Method method = class_getInstanceMethod(cls, setter);
    if (!method) return;
    // Override inherited setters locally. Never change GCControllerDirectionPad.
    originalSetter = (void *)method_getImplementation(method);
    class_replaceMethod(cls, setter, (IMP)setScrollHandler, method_getTypeEncoding(method));
}
