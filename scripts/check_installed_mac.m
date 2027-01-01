// Look up active user fonts by name in a fresh process, without registering any.
#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>

static NSString *referenceVersion(NSString *path) {
    NSURL *url = [NSURL fileURLWithPath:path];
    NSArray *descriptors = CFBridgingRelease(CTFontManagerCreateFontDescriptorsFromURL(
        (__bridge CFURLRef)url));
    if (descriptors.count != 1) return nil;
    CTFontRef font = CTFontCreateWithFontDescriptor(
        (__bridge CTFontDescriptorRef)descriptors.firstObject, 14, NULL);
    NSString *version = CFBridgingRelease(CTFontCopyName(font, kCTFontVersionNameKey));
    CFRelease(font);
    return version;
}

int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc!=2) return 2;
        NSString *folder=[NSString stringWithUTF8String:argv[1]];
        NSFontManager *fm=NSFontManager.sharedFontManager;
        int errors=0;
        for (NSString *family in @[@"Jakeho Daily",@"Jakeho Formal",@"Jakeho Code"]) {
            BOOL code=[family isEqual:@"Jakeho Code"];
            NSArray *weights=code?@[@"Regular",@"Bold"]:@[@"Thin",@"Regular",@"Bold"];
            NSArray *members=[fm availableMembersOfFontFamily:family];
            if (members.count!=weights.count) {NSLog(@"Unexpected members for %@ %@",family,members);errors++;}
            for (NSString *weight in weights) {
                NSString *ps=[NSString stringWithFormat:@"%@-%@",[family stringByReplacingOccurrencesOfString:@" " withString:@""],weight];
                NSString *file=[ps stringByAppendingString:@".ttf"];
                NSString *reference=[folder stringByAppendingPathComponent:file];
                NSString *expectedVersion=referenceVersion(reference);
                if(!expectedVersion){NSLog(@"Cannot read version from %@",reference);errors++;continue;}
                NSFont *native=[NSFont fontWithName:ps size:14];
                if(!native){NSLog(@"Unavailable %@ (%@ expected)",ps,expectedVersion);errors++;continue;}
                CTFontRef ct=(__bridge CTFontRef)native;
                NSString *version=CFBridgingRelease(CTFontCopyName(ct,kCTFontVersionNameKey));
                NSURL *url=CFBridgingRelease(CTFontCopyAttribute(ct,kCTFontURLAttribute));
                NSArray *axes=CFBridgingRelease(CTFontCopyVariationAxes(ct));
                NSString *installed=[[NSHomeDirectory() stringByAppendingPathComponent:@"Library/Fonts"] stringByAppendingPathComponent:file];
                BOOL same=[[NSFileManager defaultManager] contentsEqualAtPath:installed andPath:reference];
                BOOL mono=(CTFontGetSymbolicTraits(ct)&kCTFontTraitMonoSpace)!=0;
                BOOL fixed=([fm traitsOfFont:native]&NSFixedPitchFontMask)!=0;
                BOOL ok=([native.fontName isEqual:ps] && [native.familyName isEqual:family] &&
                    [version isEqual:expectedVersion] && [url.path isEqual:installed] &&
                    [members filteredArrayUsingPredicate:[NSPredicate predicateWithBlock:^BOOL(NSArray *row, NSDictionary *vars) {
                        return [row[0] isEqual:ps] && [row[1] isEqual:weight];
                    }]].count==1 && same && !axes.count && code==mono && code==native.isFixedPitch && code==fixed);
                printf("%s %s %s %s %s\n",ps.UTF8String,version.UTF8String,mono?"monospaced":"proportional",url.path.UTF8String,ok?"OK":"CHECK");
                if (!ok){NSLog(@"Expected %@ at %@",expectedVersion,installed);errors++;}
                if (code) {
                    for(NSString *text in @[@"iiii",@"WWWW",@"1111",@"한글",@"東京",@"!== "]) {
                        CGFloat w=[text sizeWithAttributes:@{NSFontAttributeName:native}].width;
                        if(fabs(w-28)>.01) {NSLog(@"Unexpected grid %@ %.3f",text,w);errors++;}
                    }
                }
            }
        }
        return errors?1:0;
    }
}
