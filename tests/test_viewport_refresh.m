// clang -framework Foundation tests/test_viewport_refresh.m -o /tmp/test_viewport_refresh
#import <Foundation/Foundation.h>
#import <assert.h>

@interface Surface : NSObject
@property CGRect bounds;
@property CGSize drawableSize;
@property BOOL attached;
@property int calls;
@end
@implementation Surface
- (id)view { return self; }
- (id)window { return _attached ? self : nil; }
- (id)layer { return self; }
- (void)viewDidLayoutSubviews {}
- (BOOL)rebuildSurface {
    self.calls++;
    [self viewDidLayoutSubviews]; // A refresh may itself cause layout.
    return YES;
}
@end
@interface Renderer : Surface @end
@implementation Renderer @end

#define MOD_VIEWPORT_CONTROLLER "Renderer"
#define MOD_VIEWPORT_REFRESH_METHOD "rebuildSurface"
#include "../engine/modules/mod_viewport.m"

static void settle(void) {
    [[NSRunLoop mainRunLoop] runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.45]];
}

int main(void) {
    @autoreleasepool {
        Renderer *r = [Renderer new];
        r.attached = YES;
        r.bounds = NSMakeRect(0, 0, 600, 900);
        r.drawableSize = NSMakeSize(1600, 900);
        [r viewDidLayoutSubviews];
        settle();
        assert(!r.calls); // Never initialize the renderer on its behalf.
        [r rebuildSurface];
        for (int i = 0; i < 40; i++) {
            r.bounds = NSMakeRect(0, 0, 610 + i, 900);
            [r viewDidLayoutSubviews];
        }
        settle();
        assert(r.calls == 2);
        [r viewDidLayoutSubviews]; // Delayed layout from the same refresh.
        settle();
        assert(r.calls == 2);
        r.bounds = NSMakeRect(0, 0, 800, 450);
        [r viewDidLayoutSubviews];
        settle();
        assert(r.calls == 2); // Already correct at a different scale.
        r.bounds = NSMakeRect(0, 0, 720, 720);
        [r viewDidLayoutSubviews];
        r.attached = NO;
        settle();
        assert(r.calls == 2);
        [r release];
    }
}
