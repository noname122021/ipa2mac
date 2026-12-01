#import <Foundation/Foundation.h>

@interface AVPictureInPicturePrerollAttributes : NSObject
@property (nonatomic, readonly) id requiredLinearPlayback;
@property (nonatomic, readonly, nullable) id preferredColor;
+ (instancetype)prerollAttributesForAdContentWithRequiredLinearPlayback:(BOOL)requiredLinearPlayback;
+ (instancetype)prerollAttributesForSponsoredContentWithRequiredLinearPlayback:(BOOL)requiredLinearPlayback;
@end

@implementation AVPictureInPicturePrerollAttributes
- (id)requiredLinearPlayback { return @NO; }
- (id)preferredColor { return nil; }
+ (instancetype)prerollAttributesForAdContentWithRequiredLinearPlayback:(BOOL)requiredLinearPlayback {
    return [[self alloc] init];
}
+ (instancetype)prerollAttributesForSponsoredContentWithRequiredLinearPlayback:(BOOL)requiredLinearPlayback {
    return [[self alloc] init];
}
@end
