package dev.epv;
import com.google.gson.*;
import java.awt.image.BufferedImage;
import java.awt.Graphics2D;
import java.io.ByteArrayInputStream;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import java.util.Base64;
import javax.imageio.ImageIO;
import net.minecraft.client.gui.GuiGraphicsExtractor;

/** Front-facing pixel-art portrait, with the skin's original outer layers. */
final class SkinPortrait {
    static void load(JsonObject identity) {
        try {
            if(!identity.has("texture")) return;
            JsonObject skin=JsonParser.parseString(new String(Base64.getDecoder().decode(identity.get("texture").getAsString()),java.nio.charset.StandardCharsets.UTF_8)).getAsJsonObject().getAsJsonObject("textures").getAsJsonObject("SKIN");
            URI u=URI.create(skin.get("url").getAsString());
            if(!"textures.minecraft.net".equalsIgnoreCase(u.getHost())||!u.getPath().matches("/texture/[a-fA-F0-9]+"))return;
            u=URI.create("https://textures.minecraft.net"+u.getPath());
            var response=ProfileApi.HTTP.send(HttpRequest.newBuilder(u).timeout(Duration.ofSeconds(8)).build(),HttpResponse.BodyHandlers.ofByteArray());
            if(response.statusCode()!=200||response.body().length>1048576)return;
            BufferedImage src=ImageIO.read(new ByteArrayInputStream(response.body()));
            if(src==null||src.getWidth()!=64||(src.getHeight()!=32&&src.getHeight()!=64))return;
            boolean modern=src.getHeight()==64; boolean slim=skin.has("metadata")&&skin.getAsJsonObject("metadata").has("model")&&"slim".equals(skin.getAsJsonObject("metadata").get("model").getAsString()); int aw=slim?3:4;
            BufferedImage dst=new BufferedImage(16,32,BufferedImage.TYPE_INT_ARGB); Graphics2D g=dst.createGraphics();
            part(g,src,4,0,8,8,8,8);part(g,src,4,8,8,12,20,20);
            part(g,src,4-aw,8,aw,12,44,20);part(g,src,12,8,aw,12,modern?36:44,modern?52:20);
            part(g,src,4,20,4,12,4,20);part(g,src,8,20,4,12,modern?20:4,modern?52:20);
            part(g,src,4,0,8,8,40,8);
            if(modern){part(g,src,4,8,8,12,20,36);part(g,src,4-aw,8,aw,12,44,36);part(g,src,12,8,aw,12,52,52);part(g,src,4,20,4,12,4,36);part(g,src,8,20,4,12,4,52);}
            g.dispose();JsonArray pixels=new JsonArray();for(int y=0;y<32;y++)for(int x=0;x<16;x++)pixels.add(dst.getRGB(x,y));identity.add("skin_pixels",pixels);
        }catch(Exception ignored){}
    }
    private static void part(Graphics2D g,BufferedImage s,int x,int y,int w,int h,int u,int v){g.drawImage(s,x,y,x+w,y+h,u,v,u+w,v+h,null);}
    static boolean draw(GuiGraphicsExtractor g,JsonObject id,int x,int y,int scale){
        if(!id.has("skin_pixels"))return false;JsonArray a=id.getAsJsonArray("skin_pixels");if(a.size()!=512)return false;
        for(int row=0;row<32;row++){int col=0;while(col<16){int c=a.get(row*16+col).getAsInt(),end=col+1;while(end<16&&a.get(row*16+end).getAsInt()==c)end++;if((c>>>24)!=0)g.fill(x+col*scale,y+row*scale,x+end*scale,y+(row+1)*scale,c);col=end;}}return true;
    }
}
