// clang -framework Foundation -framework GameController tests/test_mouse_scroll_axis.m -o /tmp/test_scroll
#import <assert.h>
#include "../engine/modules/mouse_scroll_axis.m"

int main(void) {
    @autoreleasepool {
        __block float outX, outY;
        __block int calls = 0;
        ScrollHandler handler = ^(GCControllerDirectionPad *pad, float x, float y) {
            calls++;
            outX = x;
            outY = y;
        };
        forwardScroll(handler, nil, 0, -15);
        assert(calls == 1 && outX == -15 && outY == -15);
        forwardScroll(handler, nil, 0, 15);
        assert(calls == 2 && outX == 15 && outY == 15);
        forwardScroll(handler, nil, -2, 8);
        assert(calls == 3 && outX == -2 && outY == 8);
        forwardScroll(handler, nil, 3, 0);
        assert(calls == 4 && outX == 3 && outY == 0);
        forwardScroll(handler, nil, 0, 0);
        assert(calls == 5 && outX == 0 && outY == 0);
    }
}
