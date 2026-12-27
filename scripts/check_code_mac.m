// Register both files only in this process and verify the native Bold link.
#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>

static int checkFace(NSFont *font, BOOL bold) {
    CTFontRef ct = (__bridge CTFontRef)font;
    NSFontTraitMask traits = [NSFontManager.sharedFontManager traitsOfFont:font];
    CTFontSymbolicTraits flags = CTFontGetSymbolicTraits(ct);
    if (!font.isFixedPitch || !(flags & kCTFontTraitMonoSpace) ||
        !(traits & NSFixedPitchFontMask) || !!(flags & kCTFontTraitBold) != bold ||
        !!(traits & NSBoldFontMask) != bold || ![font.familyName isEqual:@"Jakeho Code"]) return -1;
    NSArray *axes = CFBridgingRelease(CTFontCopyVariationAxes(ct));
    if (axes.count) return -1;
    NSArray *samples = @[@"iiii", @"WWWW", @"1111", @"8888", @"한글", @"A한1", @"漢字", @"かな", @"->=>", @"!== ", @"=== ", @"<= >"];
    int cases=0;
    for (int size=10; size<=32; size++) for (int liga=0; liga<=1; liga++) {
        NSDictionary *a=@{NSFontAttributeName:[NSFont fontWithName:font.fontName size:size], NSLigatureAttributeName:@(liga)};
        for (NSString *sample in samples) {
            NSAttributedString *s = [[NSAttributedString alloc] initWithString:sample attributes:a];
            CTLineRef line = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)s);
            double width = CTLineGetTypographicBounds(line,NULL,NULL,NULL);
            CFRelease(line);
            if (fabs(width-size*2)>.01 || fabs(s.size.width-size*2)>.01) {
                NSLog(@"%@ %@ %d %d actual %.3f AppKit %.3f",font.fontName,sample,size,liga,width,s.size.width);
                return -1;
            }
            cases++;
        }
    }
    return cases;
}

int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc != 2) return 2;
        NSString *folder=[NSString stringWithUTF8String:argv[1]];
        NSArray *names=@[@"JakehoCode-Regular", @"JakehoCode-Bold"];
        for (NSString *name in names) {
            NSString *path=[folder stringByAppendingPathComponent:[name stringByAppendingPathExtension:@"ttf"]];
            NSURL *url=[NSURL fileURLWithPath:path];
            CFErrorRef error=NULL;
            if (!CTFontManagerRegisterFontsForURL((__bridge CFURLRef)url,kCTFontManagerScopeProcess,&error)) {
                // An active copy is acceptable only if it matches this release exactly.
                NSError *e=CFBridgingRelease(error);
                if (e.code!=kCTFontManagerErrorAlreadyRegistered) {NSLog(@"%@",e);return 3;}
            }
        }
        NSFontManager *fm=NSFontManager.sharedFontManager;
        NSArray *members=[fm availableMembersOfFontFamily:@"Jakeho Code"];
        NSLog(@"Jakeho Code faces %@",members);
        if (members.count!=2) return 4;
        int total=0;
        for (NSString *name in names) {
            NSFont *font=[NSFont fontWithName:name size:14];
            if (!font || ![font.fontName isEqual:name]) return 5;
            NSURL *resolved=CFBridgingRelease(CTFontCopyAttribute((__bridge CTFontRef)font,kCTFontURLAttribute));
            NSString *path=[folder stringByAppendingPathComponent:[name stringByAppendingPathExtension:@"ttf"]];
            if (!resolved || ![[NSFileManager defaultManager] contentsEqualAtPath:resolved.path andPath:path]) return 6;
            int count=checkFace(font,[name isEqual:names[1]]);
            if (count<0) return 7;
            total+=count;
        }
        NSFont *regular=[NSFont fontWithName:names[0] size:14];
        NSFont *bold=[fm convertFont:regular toHaveTrait:NSBoldFontMask];
        if (![bold.fontName isEqual:names[1]] ||
            ![[fm convertFont:bold toNotHaveTrait:NSBoldFontMask].fontName isEqual:names[0]]) return 8;
        printf("Regular and Bold are linked and monospaced in AppKit and Core Text. %d grid checks passed.\n",total);
    }
    return 0;
}
