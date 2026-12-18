// clang -framework AppKit tests/test_quiet_key_repeat.m -o /tmp/test_quiet_key_repeat
#import <AppKit/AppKit.h>
#import <assert.h>
#include "../engine/modules/quiet_key_repeat.m"

static NSEvent *key(BOOL repeat) {
    return [NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint
        modifierFlags:0 timestamp:0 windowNumber:0 context:nil characters:@"w"
        charactersIgnoringModifiers:@"w" isARepeat:repeat keyCode:13];
}

int main(void) {
    @autoreleasepool {
        SEL down = @selector(keyDown:);
        NSEvent *first = key(NO), *again = key(YES);
        int prompts = 0;
        for (NSEvent *event in @[first, again, again, again, first])
            if (!quietRepeat(down, event)) prompts++;
        assert(prompts == 2);
        assert(!quietRepeat(down, first));
        assert(quietRepeat(down, again));
        assert(!quietRepeat(@selector(keyUp:), again));
        assert(!quietRepeat(down, nil));
        NSEvent *mouse = [NSEvent mouseEventWithType:NSEventTypeMouseMoved
            location:NSZeroPoint modifierFlags:0 timestamp:0 windowNumber:0
            context:nil eventNumber:0 clickCount:0 pressure:0];
        assert(!quietRepeat(down, mouse));
    }
}
