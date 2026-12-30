package dev.epv;
import com.google.gson.*;
import net.fabricmc.loader.api.FabricLoader;
import java.net.URI;
import java.net.http.*;
import java.nio.file.*;
import java.time.Duration;
import java.util.concurrent.*;

final class ProfileApi {
    static final HttpClient HTTP = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(8)).build();
    static CompletableFuture<JsonObject> load(String name, boolean summary) {
        return CompletableFuture.supplyAsync(() -> {
            try {
                Path file = FabricLoader.getInstance().getConfigDir().resolve("enhancedprofileview.json");
                if (Files.notExists(file)) { Files.createDirectories(file.getParent()); Files.writeString(file,"{\"endpoint\":\"http://localhost:8787\"}\n"); }
                String base = JsonParser.parseString(Files.readString(file)).getAsJsonObject().get("endpoint").getAsString().strip();
                if (base.isEmpty()) throw new IllegalStateException("Configure endpoint in config/enhancedprofileview.json");
                URI uri = URI.create(base.replaceAll("/+$", "") + "/profile/" + name + (summary?"/summary":""));
                if (!"https".equals(uri.getScheme()) && !("http".equals(uri.getScheme()) && "localhost".equals(uri.getHost()))) throw new IllegalStateException("Endpoint must use HTTPS (localhost HTTP allowed)");
                var response = HTTP.send(HttpRequest.newBuilder(uri).timeout(Duration.ofSeconds(120)).header("Accept","application/json").GET().build(), HttpResponse.BodyHandlers.ofString());
                if (response.statusCode()!=200) throw new IllegalStateException("Profile service returned HTTP " + response.statusCode());
                JsonObject result=JsonParser.parseString(response.body()).getAsJsonObject();
                if(!summary&&result.has("identity")&&result.get("identity").isJsonObject()) SkinPortrait.load(result.getAsJsonObject("identity"));
                return result;
            } catch (Exception e) { throw new CompletionException(e); }
        });
    }
}
