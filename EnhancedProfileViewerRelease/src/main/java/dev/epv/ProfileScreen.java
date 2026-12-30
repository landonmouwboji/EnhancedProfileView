package dev.epv;
import com.google.gson.*;
import com.mojang.authlib.GameProfile;
import com.mojang.authlib.properties.Property;
import com.mojang.authlib.properties.PropertyMap;
import com.google.common.collect.ImmutableMultimap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.ResolvableProfile;
import net.minecraft.world.item.component.DyedItemColor;
import net.minecraft.world.item.component.CustomModelData;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import java.util.*;
import java.nio.charset.StandardCharsets;

final class ProfileScreen extends Screen {
    private static final String[] TABS={"Overview","Skills","Gear","Pets","Dungeons","Slayer","Accessories"};
    private static final int BG=0xff10171b,PANEL=0xff1a272d,ACCENT=0xff55dfa3,MUTED=0xff9db2ba,WHITE=0xffedf7f5;
    private final String name;
    private EditBox search;
    private JsonArray profiles=new JsonArray();
    private final Map<JsonObject,ItemStack> icons=new IdentityHashMap<>();
    private int selected,tab,scroll,x,y,w,h,bodyTop,bodyBottom;
    private String status="Loading profile...";
    private boolean started;
    private JsonObject lastHovered;
    private int tooltipOffset;
    private JsonObject identity=new JsonObject(), opened=null;

    private final List<Hit> hits=new ArrayList<>();
    private record Hit(int x,int y,int w,int h,JsonObject row) {}
    private record Line(List<JsonObject> items, boolean grid) {}
    ProfileScreen(String name){super(Component.literal("EnhancedProfileView"));this.name=name;}
    @Override protected void init(){
        w=Math.min(width-12,Math.max(300,(int)(width*.57))); h=Math.min(height-12,Math.max(160,(int)(height*.65)));
        x=(width-w)/2;y=(height-h)/2;bodyTop=y+70;bodyBottom=y+h-29;
        controls(); if(!started){started=true;fetch();}
    }
    private int requestVersion;
    private boolean loadingDetails;
    private String detailError="";
    private JsonObject parentBrowser;
    private void fetch(){
        int version=++requestVersion; profiles=new JsonArray();icons.clear();packModels.clear();packIndexed=false;opened=null;parentBrowser=null;identity=new JsonObject();selected=scroll=0;status="Loading profile...";loadingDetails=true;detailError="";
        ProfileApi.load(name,true).whenComplete((data,error)->Minecraft.getInstance().execute(()->{
            if(version!=requestVersion)return;
            if(error!=null){status="Profile lookup failed";loadingDetails=false;return;}
            acceptData(data,false);
            ProfileApi.load(name,false).whenComplete((full,err)->Minecraft.getInstance().execute(()->{
                if(version!=requestVersion)return;loadingDetails=false;
                if(err!=null){detailError="Details unavailable - Refresh to retry";return;}
                acceptData(full,true);
            }));
        }));
    }
    private void acceptData(JsonObject data,boolean full){
        String previous=str(profile(),"profile_id");profiles=data.has("profiles")&&data.get("profiles").isJsonArray()?data.getAsJsonArray("profiles"):new JsonArray();selected=0;
        if(!previous.isEmpty())for(int i=0;i<profiles.size();i++)if(previous.equals(str(profiles.get(i).getAsJsonObject(),"profile_id")))selected=i;
        status=profiles.isEmpty()?"No accessible profiles":"";identity=data.has("identity")&&data.get("identity").isJsonObject()?data.getAsJsonObject("identity"):new JsonObject();
        if(full){icons.clear();opened=null;parentBrowser=null;}
    }
    private void controls(){
        clearWidgets(); int searchW=Math.max(65,w/3-55); int searchX=x+w-34-50-searchW; search=new EditBox(font,searchX,y+5,searchW,20,Component.literal("Player username")); search.setMaxLength(16); search.setValue(name); addRenderableWidget(search); addRenderableWidget(Button.builder(Component.literal("Search"),b->searchPlayer()).bounds(x+w-34-50,y+5,50,20).build()); int tw=(w-16)/TABS.length;
        for(int i=0;i<TABS.length;i++){final int t=i;addRenderableWidget(Button.builder(Component.literal(TABS[i]),b->{tab=t;scroll=0;opened=null;parentBrowser=null;}).bounds(x+8+i*tw,y+32,tw-1,20).build());}
        addRenderableWidget(Button.builder(Component.literal("Profile >"),b->{if(!profiles.isEmpty()){selected=(selected+1)%profiles.size();scroll=0;opened=null;parentBrowser=null;}}).bounds(x+8,y+h-24,70,18).build());
        addRenderableWidget(Button.builder(Component.literal("Refresh"),b->fetch()).bounds(x+82,y+h-24,50,18).build());
        addRenderableWidget(Button.builder(Component.literal("X"),b->onClose()).bounds(x+w-26,y+6,18,18).build());
    }
    private void searchPlayer(){String value=search.getValue().strip();if(value.matches("[A-Za-z0-9_]{1,16}")) Minecraft.getInstance().gui.setScreen(new ProfileScreen(value));}
    @Override public boolean keyPressed(KeyEvent event){if(search!=null&&search.isFocused()&&(event.key()==257||event.key()==335)){searchPlayer();return true;}return super.keyPressed(event);}
    private JsonObject profile(){return profiles.isEmpty()?new JsonObject():profiles.get(selected).getAsJsonObject();}
    private String str(JsonObject o,String k){JsonElement e=o.get(k);return e!=null&&e.isJsonPrimitive()?e.getAsString():"";}
    private JsonArray rows(){JsonElement e=opened!=null?opened.get("contents"):profile().get(TABS[tab].toLowerCase(Locale.ROOT));return e!=null&&e.isJsonArray()?e.getAsJsonArray():new JsonArray();}
    private boolean hasIdentity(){return tab==0&&!identity.entrySet().isEmpty()&&w>=270;}
    private int identityW(){return Math.max(105,Math.min(170,(w-24)/3));}
    private int contentX(){return x+8+(hasIdentity()?identityW()+8:0);}
    private int contentW(){return x+w-12-contentX();}
    private int cols(){return Math.max(1,contentW()/30);}
    private boolean isTile(JsonObject r){return opened!=null||tab==2||tab==3||((tab==4||tab==6)&&!str(r,"item").isEmpty());}
    private List<Line> lines(){
        List<Line> out=new ArrayList<>();List<JsonObject> tiles=new ArrayList<>();int columns=opened!=null?Math.min(9,Math.max(1,contentW()/20)):cols();
        for(JsonElement e:rows()){
            if(!e.isJsonObject())continue;JsonObject r=e.getAsJsonObject();
            if(!str(r,"kind").equals("heading")&&isTile(r)){
                tiles.add(r);if(tiles.size()==columns){out.add(new Line(tiles,true));tiles=new ArrayList<>();}
            }else{if(!tiles.isEmpty()){out.add(new Line(tiles,true));tiles=new ArrayList<>();}out.add(new Line(List.of(r),false));if(tab==2&&opened==null&&str(r,"kind").equals("heading"))columns=str(r,"label").equals("Inventory")?Math.min(9,cols()):cols();}
        }
        if(!tiles.isEmpty())out.add(new Line(tiles,true));return out;
    }
    private int lineHeight(Line l){if(opened!=null&&l.grid)return 20;return !l.grid&&l.items.get(0).has("extra")?52:32;}
    private int visibleLines(){return Math.max(1,(bodyBottom-bodyTop)/32);}
    private int totalLines(){return lines().size();}
    private int maxScroll(){List<Line> ls=lines();int used=0,i=ls.size();while(i>0&&used+lineHeight(ls.get(i-1))<=bodyBottom-bodyTop){used+=lineHeight(ls.get(--i));}return Math.max(0,Math.min(ls.size()-1,i));}
    @Override public boolean mouseScrolled(double mx,double my,double dx,double dy){
        if(lastHovered!=null&&dy!=0&&tooltip(lastHovered).size()>Math.max(2,(height-28)/11)){tooltipOffset=Math.max(0,Math.min(Math.max(0,tooltip(lastHovered).size()-Math.max(2,(height-28)/11)),tooltipOffset-(int)Math.signum(dy)*4));return true;}
        if(mx>=x&&mx<x+w&&my>=y&&my<y+h){if(opened!=null||tab==5||(tab==1&&skillsFit())||(tab==4&&dungeonsFit())||(tab==2&&opened==null&&gearFits()))return true;if(dy!=0)scroll=Math.max(0,Math.min(maxScroll(),scroll-(int)Math.signum(dy)*2));return true;}
        return super.mouseScrolled(mx,my,dx,dy);
    }
    @Override public boolean mouseClicked(net.minecraft.client.input.MouseButtonEvent event,boolean doubleClick){
        if(event.button()==0){double mx=event.x(),my=event.y();
            if(opened!=null&&mx>=x+8&&mx<x+66&&my>=y+55&&my<bodyTop){opened=parentBrowser;parentBrowser=null;scroll=0;return true;}
            for(Hit hit:hits)if(mx>=hit.x&&mx<hit.x+hit.w&&my>=hit.y&&my<hit.y+hit.h&&str(hit.row,"kind").equals("container")){parentBrowser=opened!=null&&opened.has("set_browser")?opened:null;opened=hit.row;scroll=0;lastHovered=null;return true;}
        }return super.mouseClicked(event,doubleClick);
    }
    private int rarity(String s){return switch(s){case "COMMON"->0xffb7b7b7;case "UNCOMMON"->0xff55ff55;case "RARE"->0xff5555ff;case "EPIC"->0xffaa00aa;case "LEGENDARY"->0xffffaa00;case "MYTHIC"->0xffff55ff;case "DIVINE"->0xff55ffff;case "SPECIAL","VERY SPECIAL"->0xffff5555;default->MUTED;};}
    private ItemStack icon(JsonObject r){return icons.computeIfAbsent(r,o->{
        ItemStack item=new ItemStack(Items.BARRIER);
        try{String id=str(o,"item");if(!id.isEmpty())item=new ItemStack(BuiltInRegistries.ITEM.getValue(Identifier.parse("minecraft:"+id)));if(item.isEmpty())item=new ItemStack(Items.BARRIER);
            String t=str(o,"texture");if(!t.isEmpty()){
                item=new ItemStack(Items.PLAYER_HEAD);
                var props=new PropertyMap(ImmutableMultimap.of("textures",new Property("textures",t,str(o,"signature").isEmpty()?null:str(o,"signature"))));
                item.set(DataComponents.PROFILE,ResolvableProfile.createResolved(new GameProfile(UUID.nameUUIDFromBytes(t.getBytes(StandardCharsets.UTF_8)),"EPV",props)));
            }
            String model=str(o,"item_model");
            if((model.isEmpty()||model.equals("minecraft:paper"))&&str(o,"base_item").equals("paper")&&!str(o,"skyblock_id").isEmpty())model=packModel(str(o,"skyblock_id"));
            if(!model.isEmpty()){
                Identifier mid=Identifier.parse(model);
                // Use the installed server resource pack's actual item definition.
                if(Minecraft.getInstance().getResourceManager().getResource(Identifier.parse(mid.getNamespace()+":items/"+mid.getPath()+".json")).isPresent()){
                    String base=str(o,"base_item");
                    if(!base.isEmpty() && !base.equals("player_head")){ItemStack original=new ItemStack(BuiltInRegistries.ITEM.getValue(Identifier.parse("minecraft:"+base)));if(!original.isEmpty())item=original;}
                    item.set(DataComponents.ITEM_MODEL,mid);
                }
            }
            if(o.has("custom_model_data")&&o.get("custom_model_data").isJsonObject()){
                JsonObject d=o.getAsJsonObject("custom_model_data");
                List<Float> fs=new ArrayList<>();List<Boolean> bs=new ArrayList<>();List<String> ss=new ArrayList<>();List<Integer> cs=new ArrayList<>();
                if(d.has("floats"))for(JsonElement e:d.getAsJsonArray("floats"))fs.add(e.getAsFloat());
                if(d.has("flags"))for(JsonElement e:d.getAsJsonArray("flags"))bs.add(e.getAsBoolean());
                if(d.has("strings"))for(JsonElement e:d.getAsJsonArray("strings"))ss.add(e.getAsString());
                if(d.has("colors"))for(JsonElement e:d.getAsJsonArray("colors"))cs.add(e.getAsInt());
                item.set(DataComponents.CUSTOM_MODEL_DATA,new CustomModelData(fs,bs,ss,cs));
            }
            if(o.has("dye_color"))item.set(DataComponents.DYED_COLOR,new DyedItemColor(o.get("dye_color").getAsInt()));
        }catch(Exception ignored){}return item;
    });}
    private final Map<String,String> packModels=new HashMap<>();
    private boolean packIndexed=false;
    private String packModel(String id){
        if(!packIndexed){
            packIndexed=true;
            var matches=Minecraft.getInstance().getResourceManager().listResources("items",p->p.getNamespace().equals("hypixel_skyblock")&&p.getPath().endsWith(".json"));
            for(Identifier found:matches.keySet()){
                String path=found.getPath(),key=path.substring(path.lastIndexOf('/')+1,path.length()-5);
                String model=found.getNamespace()+":"+path.substring(6,path.length()-5);
                packModels.merge(key,model,(oldValue,newValue)->oldValue.equals(newValue)?oldValue:"");
            }
        }
        return packModels.getOrDefault(id.toLowerCase(Locale.ROOT),"");
    }
    private List<Component> tooltip(JsonObject r){
        List<Component> list=new ArrayList<>();JsonElement e=r.get("tooltip");
        if(e!=null&&e.isJsonArray())for(JsonElement l:e.getAsJsonArray())if(l.isJsonPrimitive())list.add(Component.literal(l.getAsString()));
        if(list.isEmpty()){list.add(Component.literal(str(r,"label")));list.add(Component.literal(str(r,"value")));}
        return list;
    }
    @Override public void extractBackground(GuiGraphicsExtractor g,int mx,int my,float delta){g.fill(0,0,width,height,0x66000000);}
    @Override public void extractRenderState(GuiGraphicsExtractor g,int mx,int my,float delta){
        g.fill(x-1,y-1,x+w+1,y+h+1,0xff41685a);g.fill(x,y,x+w,y+h,BG);g.fill(x,y,x+w,y+28,PANEL);
        g.text(font,"ENHANCED / PROFILE VIEW",x+8,y+5,ACCENT,false);
        g.text(font,font.plainSubstrByWidth(name+"  |  "+str(profile(),"name"),Math.max(40,w*2/3-30)),x+8,y+17,WHITE,false);
        if(opened!=null){g.fill(x+8,y+55,x+66,bodyTop-1,PANEL);scaledCenter(g,Component.literal("< Back"),x+8,y+56,58,ACCENT,1.35f);g.text(font,str(opened,"label"),x+74,y+57,WHITE,false);}else g.text(font,TABS[tab].toUpperCase(Locale.ROOT),x+8,y+57,ACCENT,false);
        int tw=(w-16)/TABS.length;g.fill(x+8+tab*tw,y+52,x+8+(tab+1)*tw-1,y+54,ACCENT);
        List<Line> data=lines();scroll=Math.min(scroll,maxScroll());JsonObject hovered=null;hits.clear();
        if(hasIdentity()){
            int ix=x+8,iy=bodyTop,iw=identityW(),ih=bodyBottom-bodyTop;
            g.fill(ix,iy,ix+iw,bodyBottom,PANEL);
            int originalScale=Math.max(1,Math.min((iw-24)/16,(ih-110)/32));int scale=Math.max(1,Math.round(originalScale/1.5f));int sy=iy+Math.max(5,(ih-32*scale-90)/2);
            if(!SkinPortrait.draw(g,identity,ix+(iw-16*scale)/2,sy,scale))g.item(icon(identity),ix+(iw-16)/2,sy+8);
            String rank=str(identity,"rank"),label=str(identity,"label");
            String lvl="";JsonElement ov=profile().get("overview");if(ov!=null&&ov.isJsonArray()&&!ov.getAsJsonArray().isEmpty())lvl=str(ov.getAsJsonArray().get(0).getAsJsonObject(),"value");
            int ty=Math.max(iy+39,Math.min(bodyBottom-75,sy+32*scale+6));
            rankLine(g,rank,label,ix,ty,iw);
            int level=0;try{level=Integer.parseInt(lvl.replace(",",""));}catch(Exception ignored){}
            int[] palette={0xffaaaaaa,0xffffffff,0xffffff55,0xff55ff55,0xff00aa00,0xff55ffff,0xff00aaaa,0xff5555ff,0xffff55ff,0xffaa00aa,0xffffaa00,0xffff5555,0xffaa0000};
            Component levelText=Component.literal("SB Level: ").append(Component.literal(lvl).withColor(palette[Math.min(12,Math.max(0,level/40))]&0xffffff));scaledCenter(g,levelText,ix,ty+14,iw,WHITE,1.15f);
            boldCenter(g,"Guild: "+str(identity,"guild"),ix,ty+28,iw,WHITE);boldCenter(g,"Game Mode: "+overviewValue("Game mode"),ix,ty+42,iw,WHITE);
            Component nw=Component.literal("Networth: ").append(Component.literal(loadingDetails?"Loading...":overviewValue("Networth")).withColor(0xffd8b441 & 0xffffff));
            scaledCenter(g,nw,ix,ty+56,iw,WHITE,1.15f);
            if(textHit(mx,my,"SB Level: "+lvl,ix,ty+14,iw)){hovered=new JsonObject();JsonArray tip=new JsonArray();JsonElement xp=profile().get("sb_xp");tip.add(xp!=null&&xp.isJsonPrimitive()? (xp.getAsLong()%100)+" / 100 SkyBlock XP":"SkyBlock XP unavailable");hovered.add("tooltip",tip);}
            else if(textHit(mx,my,"Guild: "+str(identity,"guild"),ix,ty+28,iw)){hovered=new JsonObject();JsonArray tip=new JsonArray();String members=str(identity,"guild_members");tip.add(members.isEmpty()?"Guild member count unavailable":"Members: "+members+" / "+str(identity,"guild_capacity"));hovered.add("tooltip",tip);}
        }
        if(!status.isEmpty())g.text(font,font.plainSubstrByWidth(status,contentW()),contentX(),bodyTop+4,MUTED,false);
        else if(loadingDetails&&(tab==2||tab==3||tab==4||tab==6))g.text(font,"Loading detailed profile data...",contentX(),bodyTop+4,MUTED,false);
        else if(!detailError.isEmpty()&&(tab==2||tab==3||tab==4||tab==6))g.text(font,detailError,contentX(),bodyTop+4,MUTED,false);
        else if(data.isEmpty())g.text(font,"No accessible data in this section.",contentX(),bodyTop+4,MUTED,false);
        else if(tab==0){
            JsonObject overHover=drawOverview(g,mx,my);if(overHover!=null)hovered=overHover;
        }
        else if(opened!=null){hovered=opened.has("set_browser")?drawSetBrowser(g,mx,my):(opened.has("wardrobe")&&opened.get("wardrobe").getAsBoolean()?drawWardrobe(g,mx,my):drawStorage(g,mx,my));}
        else if(tab==1&&skillsFit()){hovered=drawSkills(g,mx,my);}
        else if(tab==5){hovered=drawSlayers(g,mx,my);}
        else if(tab==4&&dungeonsFit()){hovered=drawDungeons(g,mx,my);}
        else if(tab==2&&opened==null&&gearFits()){hovered=drawGear(g,mx,my);}
        else for(int i=scroll,iy=bodyTop;i<data.size();i++){
            Line line=data.get(i);int lh=lineHeight(line);if(iy+lh>bodyBottom)break;
            if(line.grid){int j=0,cell=opened!=null?20:30,slot=cell-2;for(JsonObject r:line.items){int ix=contentX()+j++*cell;g.fill(ix,iy,ix+slot,iy+slot,str(r,"kind").equals("empty")?0xff304047:rarity(str(r,"rarity")));g.fill(ix+1,iy+1,ix+slot-1,iy+slot-1,PANEL);if(str(r,"kind").equals("empty"))continue;g.item(icon(r),ix+(slot-16)/2,iy+1);
                String val=str(r,"level");if(val.isEmpty())val=str(r,"short");if(!val.isEmpty())g.text(font,val,ix+2,iy+slot-9,WHITE,false);else if(r.has("count")&&r.get("count").isJsonPrimitive()&&r.get("count").getAsInt()>1)g.text(font,str(r,"count"),ix+2,iy+slot-9,WHITE,false);
                hits.add(new Hit(ix,iy,slot,slot,r));if(mx>=ix&&mx<ix+slot&&my>=iy&&my<iy+slot)hovered=r;}}
            else{JsonObject r=line.items.get(0);int ix=contentX();if(str(r,"kind").equals("heading")){g.text(font,str(r,"label"),ix+3,iy+9,ACCENT,false);iy+=lh;continue;}
                g.fill(ix,iy,ix+contentW(),iy+lh-4,PANEL);int offset=0;if(!str(r,"item").isEmpty()){g.item(icon(r),ix+4,iy+5);offset=22;}
                int textW=r.has("extra")?contentW()/2:contentW();if(tab==1){boldCenter(g,str(r,"label"),ix,iy+lh/2-12,textW,WHITE);centered(g,str(r,"value"),ix,iy+lh/2,textW,ACCENT);}else{g.text(font,font.plainSubstrByWidth(str(r,"label"),Math.max(1,textW-10-offset)),ix+5+offset,iy+3,WHITE,false);
                g.text(font,font.plainSubstrByWidth(str(r,"value"),Math.max(1,textW-10-offset)),ix+5+offset,iy+15,ACCENT,false);}
                if(r.has("extra")){int k=0;JsonArray extras=r.getAsJsonArray("extra");for(JsonElement e:extras){JsonObject detail=e.getAsJsonObject();String key=str(detail,"label"),v=key+": "+str(detail,"value");int yy=iy+(lh-4-extras.size()*11)/2+k++*11;int c=switch(key){case "Mithril powder"->0xff55ff55;case "Gemstone powder"->0xffff55ff;case "Glacite powder"->0xff55ffff;default->WHITE;};if(key.startsWith("Heart of"))boldCenter(g,v,ix+textW,yy,contentW()-textW,c);else centered(g,v,ix+textW,yy,contentW()-textW,c);}}}
            iy+=lh;
        }
        if(opened==null&&tab!=5&&tab!=0&&!(tab==1&&skillsFit())&&!(tab==4&&dungeonsFit())&&!(tab==2&&opened==null&&gearFits())&&maxScroll()>0){int span=bodyBottom-bodyTop;int thumb=Math.max(8,span*visibleLines()/Math.max(1,totalLines()));int top=bodyTop+(span-thumb)*scroll/maxScroll();g.fill(x+w-7,bodyTop,x+w-4,bodyBottom,PANEL);g.fill(x+w-7,top,x+w-4,top+thumb,ACCENT);}

        super.extractRenderState(g,mx,my,delta);
        if(hovered!=lastHovered){lastHovered=hovered;tooltipOffset=0;}
        if(hovered!=null&&str(hovered,"kind").equals("container")){preview(g,hovered,mx,my);}
        else if(hovered!=null){List<Component> all=tooltip(hovered);int limit=Math.max(2,(height-28)/11);int start=Math.min(tooltipOffset,Math.max(0,all.size()-limit));List<Component> shown=new ArrayList<>(all.subList(start,Math.min(all.size(),start+limit)));g.setComponentTooltipForNextFrame(font,shown,mx,my);}
    }
    private boolean textHit(int mx,int my,String text,int x,int y,int w){float scale=Math.min(1.15f,(w-6f)/Math.max(1,font.width(text)));float half=font.width(text)*scale/2;return mx>=x+w/2f-half&&mx<=x+w/2f+half&&my>=y&&my<y+10*scale;}
    private void scaledCenter(GuiGraphicsExtractor g,Component text,int x,int y,int w,int color,float target){
        float scale=Math.min(target,(w-6f)/Math.max(1,font.width(text)));scale=Math.max(.35f,scale);
        g.pose().pushMatrix();g.pose().translate(x+w/2f,y);g.pose().scale(scale,scale);g.text(font,text,-font.width(text)/2,0,color,false);g.pose().popMatrix();
    }
    private String overviewValue(String key){JsonElement e=profile().get("overview");if(e!=null&&e.isJsonArray())for(JsonElement v:e.getAsJsonArray()){JsonObject r=v.getAsJsonObject();if(str(r,"label").equalsIgnoreCase(key))return str(r,"value");}return "Unavailable";}
    private List<JsonObject> section(String key){List<JsonObject> out=new ArrayList<>();JsonElement e=profile().get(key);if(e!=null&&e.isJsonArray())for(JsonElement v:e.getAsJsonArray())if(v.isJsonObject())out.add(v.getAsJsonObject());return out;}
    private String levelLabel(JsonObject r){String n=str(r,"level");if(n.isEmpty())n=str(r,"computed_level");return n.isEmpty()?"Level ?":"Level "+n;}
    private boolean inside(int mx,int my,int xx,int yy,int ww,int hh){return mx>=xx&&my>=yy&&mx<xx+ww&&my<yy+hh;}
    private void scaledIcon(GuiGraphicsExtractor g,JsonObject r,int cx,int cy,int size){g.pose().pushMatrix();g.pose().translate(cx,cy);float f=size/16f;g.pose().scale(f,f);g.item(icon(r),-8,-8);g.pose().popMatrix();}
    private void infoCard(GuiGraphicsExtractor g,List<JsonObject> entries,String title,int ix,int yy,int cw,int ch){
        g.fill(ix,yy,ix+cw,yy+ch,PANEL);int lines=entries.size()+(title.isEmpty()?0:1),step=Math.max(1,Math.min(13,(ch-2)/Math.max(1,lines))),pos=yy+(ch-lines*step)/2;
        float scale=Math.min(1.1f,step/10f);if(!title.isEmpty()){scaledCenter(g,Component.literal(title),ix,pos,cw,ACCENT,scale);pos+=step;}
        for(JsonObject r:entries){scaledCenter(g,Component.literal(str(r,"label")+": "+str(r,"value")),ix,pos,cw,WHITE,scale);pos+=step;}
    }
    private JsonObject drawOverview(GuiGraphicsExtractor g,int mx,int my){
        int ix=contentX(),cw=contentW(),span=bodyBottom-bodyTop,gap=3;
        int skh=Math.max(18,span/12), rph=Math.max(36,span/5), slh=Math.max(46,span/4), statH=Math.max(16,(span-skh-rph-slh-5*gap)/3), yy=bodyTop;
        g.fill(ix,yy,ix+cw,yy+skh,PANEL);scaledCenter(g,Component.literal("Skill Average: "+(str(profile(),"skill_average").isEmpty()?"Unavailable":str(profile(),"skill_average"))),ix,yy+Math.max(0,(skh-10)/2),cw,WHITE,1.08f);yy+=skh+gap;
        infoCard(g,section("progression"),"Reputation",ix,yy,cw,rph);yy+=rph+gap;
        for(String key:new String[]{"Purse","Bank","Magical power"}){g.fill(ix,yy,ix+cw,yy+statH,PANEL);scaledCenter(g,Component.literal(key+": "+overviewValue(key)),ix,yy+Math.max(0,(statH-10)/2),cw,WHITE,Math.min(1.06f,statH/10f));yy+=statH+gap;}
        g.fill(ix,yy,ix+cw,bodyBottom,PANEL);List<JsonObject> sl=section("slayer");int cell=cw/Math.max(1,sl.size()),size=Math.max(9,Math.min(21,bodyBottom-yy-25));JsonObject hover=null;int top=yy+Math.max(0,(bodyBottom-yy-size-27)/2);centered(g,"Slayer Levels",ix,top,cw,ACCENT);
        for(int i=0;i<sl.size();i++){JsonObject r=sl.get(i);int xx=ix+i*cell;scaledIcon(g,r,xx+cell/2,top+13+size/2,size);scaledCenter(g,Component.literal(str(r,"level").isEmpty()?"?":str(r,"level")),xx,top+15+size,cell,WHITE,1f);if(inside(mx,my,xx,top+12,cell,size+15))hover=r;}return hover;
    }

    private JsonObject drawStorage(GuiGraphicsExtractor g,int mx,int my){JsonArray items=rows();int nr=Math.max(1,(items.size()+8)/9),span=bodyBottom-bodyTop;int c=Math.max(1,Math.min((int)(contentW()*.92/9),(int)(span*.90/Math.max(1,nr))));int left=contentX()+(contentW()-9*c)/2,top=bodyTop+(span-nr*c)/2;JsonObject hover=null;for(int i=0;i<nr*9;i++){JsonObject r=i<items.size()?items.get(i).getAsJsonObject():new JsonObject();int xx=left+i%9*c,yy=top+i/9*c;boolean empty=i>=items.size()||str(r,"kind").equals("empty");g.fill(xx,yy,xx+c-2,yy+c-2,empty?0xff304047:rarity(str(r,"rarity")));g.fill(xx+1,yy+1,xx+c-3,yy+c-3,PANEL);if(empty)continue;scaledIcon(g,r,xx+c/2,yy+c/2,Math.max(1,c-8));if(str(r,"kind").equals("container"))hits.add(new Hit(xx,yy,c-2,c-2,r));if(inside(mx,my,xx,yy,c-2,c-2))hover=r;}return hover;}
    private JsonObject drawWardrobe(GuiGraphicsExtractor g,int mx,int my){
        int span=bodyBottom-bodyTop,c=Math.max(8,Math.min(48,Math.min((contentW()-20)/4,(span-36)/2))),left=contentX()+(contentW()-4*c)/2,top=bodyTop+(span-2*(c+18))/2;
        JsonObject hover=null;JsonArray items=rows();
        for(int section=0;section<2;section++){
            String label=section==0?"Armor":"Equipment";int yy=top+section*(c+18);centered(g,label,contentX(),yy,contentW(),ACCENT);JsonObject[] slots=new JsonObject[4];
            for(JsonElement e:items){if(!e.isJsonObject())continue;JsonObject r=e.getAsJsonObject();if(!label.equals(str(r,"wardrobe_section")))continue;try{int i=r.get("wardrobe_slot").getAsInt();if(i>=0&&i<4)slots[i]=r;}catch(Exception ignored){}}
            for(int i=0;i<4;i++){JsonObject r=slots[i];int xx=left+i*c,sy=yy+14;g.fill(xx,sy,xx+c-2,sy+c-2,r==null?0xff304047:rarity(str(r,"rarity")));g.fill(xx+1,sy+1,xx+c-3,sy+c-3,PANEL);if(r!=null){scaledIcon(g,r,xx+c/2,sy+c/2,Math.max(1,c-8));if(inside(mx,my,xx,sy,c-2,c-2))hover=r;}}
        }return hover;
    }
    private JsonObject drawSetBrowser(GuiGraphicsExtractor g,int mx,int my){
        JsonArray sets=rows();int n=sets.size();if(n==0)return null;int span=bodyBottom-bodyTop;
        int gap=4;int c=Math.max(12,Math.min(32,Math.min((contentW()-(n-1)*gap)/Math.max(1,n),(span-18)/4)));int total=n*c+(n-1)*gap;int left=contentX()+(contentW()-total)/2,top=bodyTop+(span-4*c)/2;JsonObject hover=null;
        for(int col=0;col<n;col++){
            JsonObject set=sets.get(col).getAsJsonObject();JsonArray items=set.getAsJsonArray("contents");
            for(int row=0;row<4;row++){
                JsonObject r=null;for(JsonElement e:items){if(!e.isJsonObject())continue;JsonObject item=e.getAsJsonObject();try{if(item.get("wardrobe_slot").getAsInt()==row){r=item;break;}}catch(Exception ignored){}}
                int xx=left+col*(c+gap),yy=top+row*c;g.fill(xx,yy,xx+c-1,yy+c-1,r==null?0xff304047:rarity(str(r,"rarity")));g.fill(xx+1,yy+1,xx+c-2,yy+c-2,PANEL);
                if(r!=null){scaledIcon(g,r,xx+c/2,yy+c/2,Math.max(1,c-6));if(inside(mx,my,xx,yy,c,c))hover=r;}
            }
        }
        return hover;
    }

    private JsonObject drawSlayers(GuiGraphicsExtractor g,int mx,int my){
        List<JsonObject> data=section("slayer");int cols=Math.min(3,Math.max(1,data.size())),nr=Math.max(1,(data.size()+cols-1)/cols),span=bodyBottom-bodyTop;
        int gap=5,cw=Math.max(1,(int)((contentW()-(cols-1)*gap)*.76/cols)),ch=Math.max(1,(int)((span-(nr-1)*gap)*.76/nr)),left=contentX()+(contentW()-cols*cw-(cols-1)*gap)/2,top=bodyTop+(span-nr*ch-(nr-1)*gap)/2;
        JsonObject hover=null;for(int i=0;i<data.size();i++){JsonObject r=data.get(i);int xx=left+i%cols*(cw+gap),yy=top+i/cols*(ch+gap);g.fill(xx,yy,xx+cw,yy+ch,PANEL);scaledIcon(g,r,xx+cw/2,yy+ch/3,Math.max(1,Math.min(40,ch/3)));boldCenter(g,str(r,"label"),xx,yy+ch*2/3-9,cw,WHITE);centered(g,levelLabel(r),xx,yy+ch*2/3+4,cw,ACCENT);if(inside(mx,my,xx,yy,cw,ch))hover=r;}return hover;
    }
    private boolean skillsFit(){return contentW()>=270&&bodyBottom-bodyTop>=150;}
    private JsonObject drawSkills(GuiGraphicsExtractor g,int mx,int my){
        List<JsonObject> skills=new ArrayList<>(),extras=new ArrayList<>();for(JsonElement e:rows()){JsonObject r=e.getAsJsonObject();skills.add(r);if(r.has("extra"))extras.add(r);}
        int lx=contentX(),lw=(contentW()-8)/2,rx=lx+lw+8,rw=contentW()-lw-8,span=bodyBottom-bodyTop;
        int header=20;g.fill(lx,bodyTop,lx+lw,bodyTop+header-2,PANEL);scaledCenter(g,Component.literal("Skill Average: "+(str(profile(),"skill_average").isEmpty()?"Unavailable":str(profile(),"skill_average"))).withStyle(net.minecraft.ChatFormatting.BOLD),lx,bodyTop+4,lw,WHITE,1.1f);
        int cols=3,nr=Math.max(1,(skills.size()+cols-1)/cols),cw=lw/cols,ch=(span-header)/nr;JsonObject hover=null;
        for(int i=0;i<skills.size();i++){JsonObject r=skills.get(i);int xx=lx+i%cols*cw,yy=bodyTop+header+i/cols*ch;g.fill(xx,yy,xx+cw-3,yy+ch-3,PANEL);scaledIcon(g,r,xx+(cw-3)/2,yy+Math.max(8,ch/3-2),Math.max(8,Math.min(28,ch/3)));scaledCenter(g,Component.literal(str(r,"label")),xx,yy+ch-23,cw-3,WHITE,1f);scaledCenter(g,Component.literal(levelLabel(r)),xx,yy+ch-12,cw-3,ACCENT,1f);if(inside(mx,my,xx,yy,cw-3,ch-3))hover=r;}
        int posY=bodyTop;for(int i=0;i<extras.size();i++){int card=i==0?span*42/100:span*12/100;JsonArray ex=extras.get(i).getAsJsonArray("extra");int yy=posY;posY+=card;g.fill(rx,yy,rx+rw,yy+card-3,PANEL);int line=Math.min(14,Math.max(9,(card-4)/Math.max(1,ex.size())));int pos=yy+(card-ex.size()*line)/2;for(JsonElement e:ex){JsonObject r=e.getAsJsonObject();String key=str(r,"label");int color=switch(key){case "Mithril powder"->0xff55ff55;case "Gemstone powder"->0xffff55ff;case "Glacite powder"->0xff55ffff;default->WHITE;};scaledCenter(g,Component.literal(key+": "+str(r,"value")),rx,pos,rw,color,1.12f);pos+=line;}}infoCard(g,section("fishing"),"Fishing Statistics",rx,posY,rw,Math.max(1,bodyBottom-posY));return hover;
    }
    private boolean dungeonsFit(){return contentW()>=428&&bodyBottom-bodyTop>=165;}
    private JsonObject drawDungeons(GuiGraphicsExtractor g,int mx,int my){
        List<JsonObject> stats=new ArrayList<>(),normal=new ArrayList<>(),master=new ArrayList<>();for(JsonElement e:rows()){JsonObject r=e.getAsJsonObject();String sh=str(r,"short");if(sh.startsWith("F"))normal.add(r);else if(sh.startsWith("M"))master.add(r);else if(!str(r,"kind").equals("heading"))stats.add(r);}
        int ix=contentX(),cw=contentW(),span=bodyBottom-bodyTop,lw=cw/2-6,rx=ix+lw+12,rw=cw-lw-12;
        JsonObject average=null;for(JsonObject r:stats)if(str(r,"label").equals("Class Average"))average=r;stats.remove(average);
        int cell=(span-34)/Math.max(1,stats.size()),yy=bodyTop;
        for(JsonObject r:stats){g.fill(ix,yy,ix+lw,yy+cell-5,PANEL);int textTop=yy+Math.max(1,(cell-5-21)/2);centered(g,str(r,"label"),ix,textTop,lw,WHITE);centered(g,str(r,"value"),ix,textTop+11,lw,ACCENT);yy+=cell;}
        JsonObject hovered=null;int step=Math.max(20,Math.min(42,rw/7)),slot=step-2;
        for(int mode=0;mode<2;mode++){var group=mode==0?normal:master;int xx=rx+(rw-group.size()*step+2)/2,top=bodyTop+(span-34)/2- (slot+22)+mode*(slot+22);centered(g,mode==0?"Normal Catacombs":"Master Mode",rx,top,rw,ACCENT);int j=0;for(JsonObject r:group){int tx=xx+j++*step,ty=top+16;g.fill(tx,ty,tx+slot,ty+slot,MUTED);g.fill(tx+1,ty+1,tx+slot-1,ty+slot-1,PANEL);scaledIcon(g,r,tx+slot/2,ty+(slot-9)/2,Math.max(10,slot-13));g.text(font,str(r,"short"),tx+2,ty+slot-9,WHITE,false);if(mx>=tx&&mx<tx+slot&&my>=ty&&my<ty+slot)hovered=r;}}
        g.fill(ix,bodyBottom-25,ix+cw,bodyBottom,PANEL);scaledCenter(g,Component.literal("Class Average: "+(average==null?"Unavailable":str(average,"value"))),ix,bodyBottom-18,cw,WHITE,1.15f);return hovered;
    }
    private int colorName(String name,int fallback){return switch(name){case "BLACK"->0xff000000;case "DARK_BLUE"->0xff0000aa;case "DARK_GREEN"->0xff00aa00;case "DARK_AQUA"->0xff00aaaa;case "DARK_RED"->0xffaa0000;case "DARK_PURPLE"->0xffaa00aa;case "GOLD"->0xffffaa00;case "GRAY"->0xffaaaaaa;case "DARK_GRAY"->0xff555555;case "BLUE"->0xff5555ff;case "GREEN"->0xff55ff55;case "AQUA"->0xff55ffff;case "RED"->0xffff5555;case "LIGHT_PURPLE"->0xffff55ff;case "YELLOW"->0xffffff55;case "WHITE"->0xffffffff;default->fallback;};}
    private void boldCenter(GuiGraphicsExtractor g,String text,int x,int y,int w,int color){scaledCenter(g,Component.literal(text),x,y,w,color,1.15f);}
    private void rankLine(GuiGraphicsExtractor g,String rank,String label,int ix,int ty,int iw){
        int base=rank.equals("MVP++")?colorName(str(identity,"monthly_color"),0xffffaa00):rank.startsWith("MVP")?0xff55ffff:rank.startsWith("VIP")?0xff55ff55:WHITE;
        int plus=rank.startsWith("MVP")?colorName(str(identity,"plus_color"),0xffff5555):0xffffaa00;
        var text=Component.empty();if(!rank.isEmpty()){text.append(Component.literal("["+rank.replace("+","")).withColor(base & 0xffffff));text.append(Component.literal(rank.substring(rank.replace("+","").length())).withColor(plus & 0xffffff));text.append(Component.literal("] ").withColor(base & 0xffffff));}text.append(Component.literal(label).withColor(base & 0xffffff));
        scaledCenter(g,text,ix,ty,iw,WHITE,1.15f);
    }
    private Map<String,List<JsonObject>> gearSections(){Map<String,List<JsonObject>> sections=new LinkedHashMap<>();List<JsonObject> current=new ArrayList<>();for(JsonElement e:rows()){if(!e.isJsonObject())continue;JsonObject r=e.getAsJsonObject();if(str(r,"kind").equals("heading")){current=new ArrayList<>();sections.put(str(r,"label"),current);}else current.add(r);}return sections;}
    private int gearCell(){return Math.max(20,Math.min(34,Math.min((contentW()*58/100)/9,(bodyBottom-bodyTop-42)/8)));}
    private boolean gearFits(){return contentW()>=420 && bodyBottom-bodyTop>=220;}
    private JsonObject drawGear(GuiGraphicsExtractor g,int mx,int my){
        var sections=gearSections();int c=gearCell(),left=contentX(),cw=contentW(),right=left+c*9+16,rightW=cw-(c*9+16);JsonObject hovered=null;
        // Inventory
        int invY=bodyTop;g.text(font,"Inventory",left+2,invY+2,ACCENT,false);int iy=invY+13,j=0;
        for(JsonObject r:sections.getOrDefault("Inventory",List.of())){int xx=left+(j%9)*c,yy=iy+(j/9)*c;j++;g.fill(xx,yy,xx+c-1,yy+c-1,str(r,"kind").equals("empty")?0xff304047:rarity(str(r,"rarity")));g.fill(xx+1,yy+1,xx+c-2,yy+c-2,PANEL);if(!str(r,"kind").equals("empty")){scaledIcon(g,r,xx+c/2,yy+c/2,Math.max(1,c-6));hits.add(new Hit(xx,yy,c,c,r));if(inside(mx,my,xx,yy,c,c))hovered=r;}}
        int invBottom=iy+((Math.max(1,j)+8)/9)*c;
        // Active armor/equipment centered below inventory
        List<JsonObject> armor=sections.getOrDefault("Active Armor",List.of()), equip=sections.getOrDefault("Active Equipment",List.of());
        int activeBlockW=Math.max(armor.size(),equip.size())*c, activeX=left+(c*9-activeBlockW)/2, ay=invBottom+10;
        g.text(font,"Active Armor",left+(c*9-font.width("Active Armor"))/2,ay+2,ACCENT,false);int rowY=ay+13;for(int i=0;i<armor.size();i++){JsonObject r=armor.get(i);int xx=activeX+i*c,yy=rowY;g.fill(xx,yy,xx+c-1,yy+c-1,str(r,"kind").equals("empty")?0xff304047:rarity(str(r,"rarity")));g.fill(xx+1,yy+1,xx+c-2,yy+c-2,PANEL);if(str(r,"kind").equals("empty"))continue;scaledIcon(g,r,xx+c/2,yy+c/2,Math.max(1,c-6));hits.add(new Hit(xx,yy,c,c,r));if(inside(mx,my,xx,yy,c,c))hovered=r;}
        int ey=rowY+c+8;g.text(font,"Active Equipment",left+(c*9-font.width("Active Equipment"))/2,ey+2,ACCENT,false);rowY=ey+13;for(int i=0;i<equip.size();i++){JsonObject r=equip.get(i);int xx=activeX+i*c,yy=rowY;g.fill(xx,yy,xx+c-1,yy+c-1,str(r,"kind").equals("empty")?0xff304047:rarity(str(r,"rarity")));g.fill(xx+1,yy+1,xx+c-2,yy+c-2,PANEL);if(str(r,"kind").equals("empty"))continue;scaledIcon(g,r,xx+c/2,yy+c/2,Math.max(1,c-6));hits.add(new Hit(xx,yy,c,c,r));if(inside(mx,my,xx,yy,c,c))hovered=r;}
        // Right side storage / buttons / loadouts
        int ry=bodyTop;g.text(font,"Storage",right+2,ry+2,ACCENT,false);int sy=ry+13;int cols=Math.max(1,rightW/c),k=0;for(JsonObject r:sections.getOrDefault("Storage",List.of())){int xx=right+(k%cols)*c,yy=sy+(k/cols)*c;k++;g.fill(xx,yy,xx+c-1,yy+c-1,str(r,"kind").equals("empty")?0xff304047:rarity(str(r,"rarity")));g.fill(xx+1,yy+1,xx+c-2,yy+c-2,PANEL);if(str(r,"kind").equals("empty"))continue;scaledIcon(g,r,xx+c/2,yy+c/2,Math.max(1,c-6));hits.add(new Hit(xx,yy,c,c,r));if(inside(mx,my,xx,yy,c,c))hovered=r;}int storageBottom=sy+((Math.max(1,k)+cols-1)/cols)*c;
        List<JsonObject> saved=sections.getOrDefault("Saved Sets",List.of());int buttonY=storageBottom+10;int bw=Math.max(70,rightW-4);for(int i=0;i<saved.size();i++){JsonObject r=saved.get(i);int yy=buttonY+i*(c+4);g.fill(right,yy,right+bw,yy+c,PANEL);scaledCenter(g,Component.literal(str(r,"label")),right,yy+(c-10)/2,bw,WHITE,1f);hits.add(new Hit(right,yy,bw,c,r));if(inside(mx,my,right,yy,bw,c))hovered=r;}int loadY=buttonY+Math.max(0,saved.size())*(c+4)+6;g.text(font,"Loadouts",right+2,loadY+2,ACCENT,false);int ly=loadY+13,m=0;for(JsonObject r:sections.getOrDefault("Loadouts",List.of())){int xx=right+(m%cols)*c,yy=ly+(m/cols)*c;m++;g.fill(xx,yy,xx+c-1,yy+c-1,str(r,"kind").equals("empty")?0xff304047:rarity(str(r,"rarity")));g.fill(xx+1,yy+1,xx+c-2,yy+c-2,PANEL);if(str(r,"kind").equals("empty"))continue;scaledIcon(g,r,xx+c/2,yy+c/2,Math.max(1,c-6));hits.add(new Hit(xx,yy,c,c,r));if(inside(mx,my,xx,yy,c,c))hovered=r;}
        return hovered;
    }

    private void centered(GuiGraphicsExtractor g,String s,int x,int y,int w,int color){String v=font.plainSubstrByWidth(s,Math.max(1,w-6));g.text(font,v,x+(w-font.width(v))/2,y,color,false);}
    private void preview(GuiGraphicsExtractor g,JsonObject container,int mx,int my){
        JsonArray items=container.getAsJsonArray("contents");
        if(container.has("set_browser")){
            int n=items.size(), cols=Math.max(1,n), cell=Math.max(1,Math.min(20,(width-16)/cols));
            int pw=Math.min(width-4,Math.max(120,cols*cell+10)),ph=32+4*cell;
            int px=Math.max(2,Math.min(width-pw-2,mx+10)),py=Math.max(2,Math.min(height-ph-2,my+10));g.nextStratum();
            g.fill(px,py,px+pw,py+ph,0xff41685a);g.fill(px+1,py+1,px+pw-1,py+ph-1,BG);
            g.text(font,str(container,"label"),px+4,py+4,ACCENT,false);
            for(int col=0;col<n;col++){
                JsonArray contents=items.get(col).getAsJsonObject().getAsJsonArray("contents");
                for(int row=0;row<4;row++){JsonObject r=null;for(JsonElement e:contents){JsonObject v=e.getAsJsonObject();if(str(v,"wardrobe_slot").equals(Integer.toString(row))){r=v;break;}}
                    int xx=px+5+col*cell,yy=py+16+row*cell;g.fill(xx,yy,xx+cell-1,yy+cell-1,r==null?PANEL:rarity(str(r,"rarity")));if(r!=null){g.fill(xx+1,yy+1,xx+cell-2,yy+cell-2,PANEL);scaledIcon(g,r,xx+cell/2,yy+cell/2,Math.max(1,cell-4));}}
            }g.text(font,"Click to inspect",px+4,py+ph-11,MUTED,false);return;
        }
        int columns=Math.min(9,Math.max(1,items.size())),rows=(items.size()+columns-1)/columns;
        int pw=Math.max(120,columns*20+10),ph=32+Math.min(rows,6)*20;
        g.nextStratum();
        int px=Math.max(2,Math.min(width-pw-2,mx+10)),py=Math.max(2,Math.min(height-ph-2,my+10));
        g.fill(px,py,px+pw,py+ph,0xff41685a);g.fill(px+1,py+1,px+pw-1,py+ph-1,BG);
        g.text(font,font.plainSubstrByWidth(str(container,"label"),pw-8),px+4,py+4,ACCENT,false);
        for(int i=0;i<Math.min(items.size(),columns*6);i++){JsonObject r=items.get(i).getAsJsonObject();int ix=px+5+(i%columns)*20,iy=py+16+(i/columns)*20;g.fill(ix,iy,ix+19,iy+19,PANEL);if(!str(r,"kind").equals("empty"))g.item(icon(r),ix+1,iy+1);}
        g.text(font,"Click to inspect",px+4,py+ph-11,MUTED,false);
    }
    @Override public boolean isPauseScreen(){return false;}
    @Override public void onClose(){Minecraft.getInstance().gui.setScreen(null);}
}
