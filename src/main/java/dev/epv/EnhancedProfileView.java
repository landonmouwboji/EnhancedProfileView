package dev.epv;
import com.mojang.brigadier.arguments.StringArgumentType;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.network.chat.Component;
import static net.fabricmc.fabric.api.client.command.v2.ClientCommands.*;

public final class EnhancedProfileView implements ClientModInitializer {
    private String pending;
    public void onInitializeClient() {
        ClientCommandRegistrationCallback.EVENT.register((dispatcher, access) -> dispatcher.register(literal("pview")
            .then(argument("username", StringArgumentType.word()).executes(ctx -> {
                String name = StringArgumentType.getString(ctx, "username");
                if (!name.matches("[A-Za-z0-9_]{1,16}")) { ctx.getSource().sendError(Component.literal("Invalid Minecraft username")); return 0; }
                pending = name; return 1;
            }))));
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (pending != null) { String name = pending; pending = null; client.gui.setScreen(new ProfileScreen(name)); }
        });
    }
}
