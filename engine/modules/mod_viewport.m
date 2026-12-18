// Opt in per controller. Never replace inherited methods on the superclass.
#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#import <objc/message.h>

@protocol ViewportSurface
- (void)setBackgroundColor:(id)color;
@end

static id viewportGet(id object, SEL selector) {
    return ((id (*)(id, SEL))objc_msgSend)(object, selector);
}

#if MOD_VIEWPORT_SORTED_EDGES
// Some engines report the long edge as width even for portrait windows.
// Preserve the engine scale whenever the reported aspect matches the view.
static int (*longEdge)(id, SEL), (*shortEdge)(id, SEL);

static int dimension(id controller, SEL selector) {
    id view = viewportGet(controller, @selector(view));
    CGRect bounds = ((CGRect (*)(id, SEL))objc_msgSend)(view, @selector(bounds));
    BOOL landscape = bounds.size.width >= bounds.size.height;
    int major = longEdge(controller, @selector(width));
    int minor = shortEdge(controller, @selector(height));
    int width = landscape ? major : minor;
    int height = landscape ? minor : major;
    CGSize size = bounds.size;
    // Before the host window exists the engine may cache a fallback screen.
    // Allow one pixel of rounding. Never resize a Metal attachment directly.
    if (size.width > 0 && size.height > 0 && width > 0 && height > 0 &&
        fabs(width * size.height - height * size.width) > size.width + size.height &&
        [view respondsToSelector:@selector(contentScaleFactor)]) {
        CGFloat scale = ((CGFloat (*)(id, SEL))objc_msgSend)(view, @selector(contentScaleFactor));
        if (scale > 0 && MAX(size.width, size.height) * scale <= INT_MAX) {
            width = MAX(1, round(size.width * scale));
            height = MAX(1, round(size.height * scale));
        }
    }
    return selector == @selector(width) ? width : height;
}

static void installSortedEdges(Class cls) {
    Method w = class_getInstanceMethod(cls, @selector(width));
    Method h = class_getInstanceMethod(cls, @selector(height));
    if (!w || !h) return;
    if (method_getTypeEncoding(w)[0] != @encode(int)[0] ||
        method_getTypeEncoding(h)[0] != @encode(int)[0]) return;
    longEdge = (void *)method_getImplementation(w);
    shortEdge = (void *)method_getImplementation(h);
    class_replaceMethod(cls, @selector(width), (IMP)dimension, method_getTypeEncoding(w));
    class_replaceMethod(cls, @selector(height), (IMP)dimension, method_getTypeEncoding(h));
}
#endif

#ifdef MOD_VIEWPORT_REFRESH_METHOD
// Only opt in for a repeatable BOOL method that updates renderer-owned buffers.
static BOOL (*refreshSurface)(id, SEL);
static SEL refreshSelector;
static char refreshState, lastRefreshSize;

static void scheduleRefresh(id controller) {
    if (!objc_getAssociatedObject(controller, &refreshState)) return;
    id view = viewportGet(controller, @selector(view));
    CGSize size = ((CGRect (*)(id, SEL))objc_msgSend)(view, @selector(bounds)).size;
    if (size.width <= 0 || size.height <= 0) return;
    NSValue *ticket = [NSValue valueWithSize:size];
    // A renderer may schedule a second layout after the callback returns.
    if ([ticket isEqual:objc_getAssociatedObject(controller, &lastRefreshSize)]) return;
    objc_setAssociatedObject(controller, &lastRefreshSize, nil, OBJC_ASSOCIATION_ASSIGN);
    objc_setAssociatedObject(controller, &refreshState, ticket, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 150 * NSEC_PER_MSEC), dispatch_get_main_queue(), ^{
        if (objc_getAssociatedObject(controller, &refreshState) != ticket ||
            !viewportGet(view, @selector(window)) || viewportGet(controller, @selector(view)) != view)
            return;
        id layer = viewportGet(view, @selector(layer));
        if (![layer respondsToSelector:@selector(drawableSize)]) return;
        CGSize pixels = ((CGSize (*)(id, SEL))objc_msgSend)(layer, @selector(drawableSize));
        if (pixels.width <= 0 || pixels.height <= 0 ||
            fabs(pixels.width * size.height - pixels.height * size.width) <= size.width + size.height)
            return;
        // Ignore synchronous layout from the refresh itself.
        objc_setAssociatedObject(controller, &refreshState, nil, OBJC_ASSOCIATION_ASSIGN);
        objc_setAssociatedObject(controller, &lastRefreshSize, ticket, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
        BOOL ok = refreshSurface(controller, refreshSelector);
        if (ok) objc_setAssociatedObject(controller, &refreshState, @YES, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    });
}

static BOOL observeRefresh(id controller, SEL selector) {
    BOOL ok = refreshSurface(controller, selector);
    objc_setAssociatedObject(controller, &refreshState, ok ? @YES : nil, OBJC_ASSOCIATION_RETAIN_NONATOMIC);
    objc_setAssociatedObject(controller, &lastRefreshSize, nil, OBJC_ASSOCIATION_ASSIGN);
    if (ok) scheduleRefresh(controller);
    return ok;
}
#endif

#if MOD_VIEWPORT_BLACK_BACKGROUND || defined(MOD_VIEWPORT_REFRESH_METHOD)
static void (*layout)(id, SEL);

static void layoutWindow(id controller, SEL selector) {
    layout(controller, selector);
#ifdef MOD_VIEWPORT_REFRESH_METHOD
    scheduleRefresh(controller);
#endif
#if MOD_VIEWPORT_BLACK_BACKGROUND
    id view = viewportGet(controller, @selector(view));
    id black = viewportGet(objc_getClass("UIColor"), @selector(blackColor));
    // Cover gaps during live resizing or when Metal cannot match the aspect.
    [(id<ViewportSurface>)view setBackgroundColor:black];
    [(id<ViewportSurface>)viewportGet(view, @selector(window)) setBackgroundColor:black];
#endif
}
#endif

__attribute__((constructor))
static void init_viewport(void) {
    Class cls = objc_getClass(MOD_VIEWPORT_CONTROLLER);
    if (!cls || !class_getInstanceMethod(cls, @selector(view))) return;
#if MOD_VIEWPORT_SORTED_EDGES
    installSortedEdges(cls);
#endif
#if MOD_VIEWPORT_BLACK_BACKGROUND || defined(MOD_VIEWPORT_REFRESH_METHOD)
    SEL sel = @selector(viewDidLayoutSubviews);
    Method m = class_getInstanceMethod(cls, sel);
    if (!m || method_getTypeEncoding(m)[0] != @encode(void)[0]) return;
#ifdef MOD_VIEWPORT_REFRESH_METHOD
    refreshSelector = sel_registerName(MOD_VIEWPORT_REFRESH_METHOD);
    Method refresh = class_getInstanceMethod(cls, refreshSelector);
    if (refresh && method_getNumberOfArguments(refresh) == 2 &&
        method_getTypeEncoding(refresh)[0] == @encode(BOOL)[0]) {
        refreshSurface = (void *)method_getImplementation(refresh);
        class_replaceMethod(cls, refreshSelector, (IMP)observeRefresh, method_getTypeEncoding(refresh));
    }
#endif
    layout = (void *)method_getImplementation(m);
    class_replaceMethod(cls, sel, (IMP)layoutWindow, method_getTypeEncoding(m));
#endif
}
