// Compile with Foundation, CoreText and AppKit. Pass a Jakeho release directory.
// Read each file directly so the test doesn't require Font Book installation.
#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>

static NSArray *descriptors(NSString *path) {
    NSArray *a=CFBridgingRelease(CTFontManagerCreateFontDescriptorsFromURL(
        (__bridge CFURLRef)[NSURL fileURLWithPath:path]));
    if (!a.count) {NSLog(@"Missing descriptors in %@",path); exit(1);}
    return a;
}
static void check(NSString *style, NSString *kind, NSArray *faces, NSArray *texts) {
    int count=0, different=0, wraps=0, positions=0, appWidths=0;
    const double sizes[]={10,11,12,13,14,15,15.5,16,17,18,19,20,22,24,26,28,32,36,48};
    for (int index=0; index<sizeof(sizes)/sizeof(*sizes);index++) @autoreleasepool {
        CGFloat size=sizes[index];
        NSMutableArray *fonts=[NSMutableArray array];
        for (id desc in faces) {
            CTFontRef f=CTFontCreateWithFontDescriptor((__bridge CTFontDescriptorRef)desc,size,NULL);
            [fonts addObject:CFBridgingRelease(f)];
            if (size==18) {
                NSString *name=CFBridgingRelease(CTFontCopyPostScriptName(f));
                NSString *version=CFBridgingRelease(CTFontCopyName(f,kCTFontVersionNameKey));
                NSDictionary *vars=CFBridgingRelease(CTFontCopyVariation(f));
                printf("%s %s %s %s\n", name.UTF8String,version.UTF8String,kind.UTF8String,vars?[vars.description stringByReplacingOccurrencesOfString:@"\n" withString:@""].UTF8String:"");
            }
        }
        for(NSString *text in texts) for(int liga=0;liga<=1;liga++) @autoreleasepool {
            double widths[3],native[3],carets[3][512];
            int breaks[3][3];
            for (int wi=0;wi<3;wi++) {
                NSDictionary *attributes=@{NSFontAttributeName:fonts[wi],NSLigatureAttributeName:@(liga)};
                NSAttributedString *attr=[[NSAttributedString alloc] initWithString:text attributes:attributes];
                CTLineRef line=CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)attr);
                widths[wi]=CTLineGetTypographicBounds(line,NULL,NULL,NULL);
                native[wi]=attr.size.width;
                for(int i=0;i<=text.length;i++)carets[wi][i]=CTLineGetOffsetForStringIndex(line,i,NULL);
                CTTypesetterRef ts=CTTypesetterCreateWithAttributedString((__bridge CFAttributedStringRef)attr);
                for(int j=0;j<3;j++)breaks[wi][j]=(int)CTTypesetterSuggestLineBreak(ts,0,widths[0]+(j-1)*0.05);
                CFRelease(ts);
                CFRelease(line);
            }
            count++;
            if(fabs(widths[1]-widths[0])>.001||fabs(widths[2]-widths[0])>.001){
                if(different++<3)printf("delta %s %.1f %d %s: %.4f %.4f %.4f\n",style.UTF8String,size,liga,text.UTF8String,widths[0],widths[1],widths[2]);
            }
            if(fabs(native[1]-native[0])>.001||fabs(native[2]-native[0])>.001)appWidths++;
            for(int i=0;i<=text.length;i++) if(fabs(carets[1][i]-carets[0][i])>.001||fabs(carets[2][i]-carets[0][i])>.001){positions++;break;}
            for(int j=0;j<3;j++)if(breaks[1][j]!=breaks[0][j]||breaks[2][j]!=breaks[0][j]){wraps++;break;}
        }
    }
    printf("%s %s %d comparisons, widths %d, caret %d, wrap %d, AppKit %d differ\n",style.UTF8String,kind.UTF8String,count,different,positions,wraps,appWidths);
    if(different || positions || wraps || appWidths)exit(3);
}
int main(int argc, char **argv){
    @autoreleasepool {
        if(argc<2)return 1;
        NSString *dir=[NSString stringWithUTF8String:argv[1]];
        NSArray *texts=@[@"!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~",@"! @ # $ % ^ & * ( ) _ + - = / ? > < , . [ ] { }",@"foo@host.dev :: $(name) => fn([1,2]) ?? 0",@"Automatically format quotes, dashes, ellipses, arrows, and math symbols as you type",@"한글은 얼마나 잘 써지나요? 어랍쇼?",@"오늘 오후 3시, 서울역에서 만나요.",@"오늘도 좋은 하루 보내세요. Hello, Seoul! 0123456789",@"if (count <= 10 && n != 0) return true;",@"0123456789 1Il| O0o Z2z B8",@"Hello, World!",@"=== !== => -> <- >= <= && || :: ~= ++ -- ??",@"값밖읽닭앉흙꽃꿈뿔쌓훑읊곬",[@"한글 너비 확인" decomposedStringWithCanonicalMapping],@"abc 你好 漢字 日本語 こんにちは カナ",@"const title = \"맑은 하늘 아래\";",@"MWMW iii... ooOO WW mm ll 11 __ // @ %", @"안녕, 서울! 🖋️ 🚀 👋"];
        for(NSString *style in @[@"Daily",@"Formal"]){
            NSString *vp=[NSString stringWithFormat:@"%@/Variable/Jakeho%@.ttf",dir,style];
            NSArray *vf=descriptors(vp);
            if(vf.count!=3)return 2;
            check(style,@"variable",vf,texts);
            NSMutableArray *fixed=[NSMutableArray array];
            for(NSString *w in @[@"Thin",@"Regular",@"Bold"]){
                NSString *path=[NSString stringWithFormat:@"%@/Static/Jakeho%@-%@.ttf",dir,style,w];
                [fixed addObject:descriptors(path).firstObject];
            }
            check(style,@"static",fixed,texts);
        }
    }
    return 0;
}
