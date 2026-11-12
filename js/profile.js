document.addEventListener("DOMContentLoaded", async () => {
    const token = localStorage.getItem("authToken");
    const photoInput = document.getElementById("profile-photo-input");
    const photo = document.getElementById("profile-photo");
    const initial = document.getElementById("profile-initial");
    const removePhotoButton = document.getElementById("remove-profile-photo");
    const photoMessage = document.getElementById("profile-photo-message");
    const loading = document.getElementById("profile-loading");
    const details = document.getElementById("profile-details");
    const errorMessage = document.getElementById("profile-error");
    const verificationResult = document.getElementById("email-verification-result");
    const settingsSection = document.getElementById("notification-settings");
    const notificationMessage = document.getElementById("notification-message");
    const notificationForm = document.getElementById("notification-form");
    const emailEnabled = document.getElementById("notification-email-enabled");
    const discordEnabled = document.getElementById("notification-discord-enabled");
    const webhookInput = document.getElementById("discord-webhook");
    const timezoneSelect = document.getElementById("notification-timezone");
    let photoStorageKey = "";
    let notificationPreferences = null;
    let clearDiscordWebhook = false;

    const setMessage = (message, isError = false) => {
        notificationMessage.textContent = message;
        notificationMessage.classList.toggle("profile-message--error", isError);
    };

    const showPhoto = (source, username) => {
        if (source) {
            photo.src = source;
            photo.alt = `${username}'s profile picture`;
            photo.hidden = false;
            initial.hidden = true;
            removePhotoButton.hidden = false;
            return;
        }
        photo.removeAttribute("src");
        photo.alt = "";
        photo.hidden = true;
        initial.textContent = username.charAt(0).toUpperCase() || "?";
        initial.hidden = false;
        removePhotoButton.hidden = true;
    };

    const fillTimezones = (selectedTimezone) => {
        let timezones = ["America/New_York", "America/Chicago", "America/Denver", "America/Los_Angeles", "UTC"];
        if (typeof Intl.supportedValuesOf === "function") {
            timezones = Intl.supportedValuesOf("timeZone");
        }
        if (!timezones.includes(selectedTimezone)) timezones.push(selectedTimezone);
        timezoneSelect.replaceChildren(...timezones.sort().map((timezone) => {
            const option = document.createElement("option");
            option.value = timezone;
            option.textContent = timezone.replaceAll("_", " ");
            option.selected = timezone === selectedTimezone;
            return option;
        }));
    };

    const renderPreferences = (preferences) => {
        notificationPreferences = preferences;
        emailEnabled.checked = preferences.email_enabled;
        emailEnabled.disabled = !preferences.email_verified;
        discordEnabled.checked = preferences.discord_enabled;
        document.getElementById("notification-time").value = preferences.digest_time;
        fillTimezones(preferences.timezone);

        const emailStatus = document.getElementById("notification-email-status");
        emailStatus.textContent = preferences.email_verified ? "Verified" : "Not verified";
        emailStatus.classList.toggle("notification-badge--success", preferences.email_verified);
        document.getElementById("verify-email").hidden = preferences.email_verified;
        document.getElementById("test-email").disabled = !preferences.email_verified;

        document.getElementById("discord-connection-status").textContent = preferences.discord_configured
            ? "A webhook is securely connected. Paste a URL only to replace it."
            : "No webhook connected.";
        document.getElementById("remove-discord-webhook").disabled = !preferences.discord_configured;
        document.getElementById("test-discord").disabled = !preferences.discord_configured;
        webhookInput.value = "";
        clearDiscordWebhook = false;
        settingsSection.hidden = false;
    };

    const verifyToken = new URLSearchParams(window.location.search).get("verify_token");
    if (verifyToken) {
        verificationResult.hidden = false;
        verificationResult.textContent = "Verifying your email address…";
        try {
            await API.verifyEmail(verifyToken);
            verificationResult.textContent = "Your email address is verified. You can now enable email notifications.";
            verificationResult.classList.add("profile-verification--success");
        } catch (error) {
            verificationResult.textContent = error.message;
            verificationResult.classList.add("profile-verification--error");
        }
        history.replaceState({}, "", window.location.pathname);
    }

    if (!token) {
        loading.hidden = true;
        errorMessage.hidden = false;
        errorMessage.innerHTML = 'Sign in to view your profile and notification settings. <a href="login.html">Sign in</a>';
        return;
    }

    try {
        const [profileResponse, preferences] = await Promise.all([
            fetch(`${API_BASE_URL}/profile/me`, { headers: getAuthHeaders() }),
            API.getNotificationPreferences()
        ]);
        if (!profileResponse.ok) {
            if (profileResponse.status === 401 || profileResponse.status === 403) {
                localStorage.removeItem("authToken");
                window.location.href = "login.html";
                return;
            }
            throw new Error(`Profile request failed: ${profileResponse.status}`);
        }
        const user = await profileResponse.json();
        document.getElementById("username").textContent = user.username;
        document.getElementById("email").textContent = user.email;
        photoStorageKey = `niner-atlas-profile-photo:${user.username}`;
        showPhoto(localStorage.getItem(photoStorageKey), user.username);
        renderPreferences(preferences);
        photoInput.disabled = false;
        loading.hidden = true;
        details.hidden = false;
    } catch (error) {
        console.error("Failed to load profile:", error);
        loading.hidden = true;
        errorMessage.hidden = false;
    }

    photoInput.addEventListener("change", () => {
        const file = photoInput.files[0];
        photoMessage.textContent = "";
        if (!file) return;
        if (!file.type.startsWith("image/")) {
            photoMessage.textContent = "Please select an image file.";
            photoInput.value = "";
            return;
        }
        if (file.size > 2 * 1024 * 1024) {
            photoMessage.textContent = "That image is larger than 2 MB.";
            photoInput.value = "";
            return;
        }
        const reader = new FileReader();
        reader.addEventListener("load", () => {
            try {
                localStorage.setItem(photoStorageKey, reader.result);
                showPhoto(reader.result, document.getElementById("username").textContent);
                photoMessage.textContent = "Profile photo updated.";
            } catch (error) {
                photoMessage.textContent = "The photo could not be saved in this browser.";
            }
            photoInput.value = "";
        });
        reader.readAsDataURL(file);
    });

    removePhotoButton.addEventListener("click", () => {
        localStorage.removeItem(photoStorageKey);
        showPhoto("", document.getElementById("username").textContent);
        photoMessage.textContent = "Profile photo removed.";
    });

    document.getElementById("verify-email").addEventListener("click", async (event) => {
        event.currentTarget.disabled = true;
        setMessage("Sending verification email…");
        try {
            const result = await API.requestEmailVerification();
            setMessage(result.message);
        } catch (error) {
            setMessage(error.message, true);
        } finally {
            event.currentTarget.disabled = false;
        }
    });

    document.getElementById("remove-discord-webhook").addEventListener("click", () => {
        clearDiscordWebhook = true;
        discordEnabled.checked = false;
        webhookInput.value = "";
        document.getElementById("discord-connection-status").textContent = "Webhook will be removed when you save.";
    });

    ["email", "discord"].forEach((channel) => {
        document.getElementById(`test-${channel}`).addEventListener("click", async (event) => {
            event.currentTarget.disabled = true;
            setMessage(`Sending ${channel} test…`);
            try {
                const result = await API.sendNotificationTest(channel);
                setMessage(result.message);
            } catch (error) {
                setMessage(error.message, true);
            } finally {
                event.currentTarget.disabled = false;
            }
        });
    });

    notificationForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const saveButton = document.getElementById("save-notifications");
        saveButton.disabled = true;
        setMessage("Saving…");
        try {
            const updated = await API.updateNotificationPreferences({
                email_enabled: emailEnabled.checked,
                discord_enabled: discordEnabled.checked,
                digest_time: document.getElementById("notification-time").value,
                timezone: timezoneSelect.value,
                discord_webhook_url: webhookInput.value.trim() || null,
                clear_discord_webhook: clearDiscordWebhook
            });
            renderPreferences(updated);
            setMessage("Notification settings saved.");
        } catch (error) {
            setMessage(error.message, true);
        } finally {
            saveButton.disabled = false;
        }
    });

    document.getElementById("profile-signout").addEventListener("click", () => {
        localStorage.removeItem("authToken");
        window.location.href = "index.html";
    });
});
