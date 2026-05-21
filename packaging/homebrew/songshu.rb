class Songshu < Formula
  include Language::Python::Virtualenv

  desc "Always-on LLM agent platform"
  homepage "https://github.com/<your-org>/songshu"
  # Stable source should point at the semver-named sdist asset attached by
  # scripts/release.py, not the CalVer tag tarball.
  # TODO(Z8): replace placeholder origin before publishing packages.
  url "https://github.com/<your-org>/songshu/releases/download/v0.13.0/songshu-0.13.0.tar.gz"
  sha256 "<replace-with-release-asset-sha256>"
  license "MIT"

  depends_on "certifi" => :no_linkage
  depends_on "cryptography" => :no_linkage
  depends_on "libyaml"
  depends_on "python@3.14"

  pypi_packages ignore_packages: %w[certifi cryptography pydantic]

  # Refresh resource stanzas after bumping the source url/version:
  #   brew update-python-resources --print-only songshu

  def install
    venv = virtualenv_create(libexec, "python3.14")
    venv.pip_install resources
    venv.pip_install buildpath

    pkgshare.install "skills", "optional-skills"

    %w[songshu songshu-agent songshu-acp hermes hermes-agent hermes-acp].each do |exe|
      next unless (libexec/"bin"/exe).exist?

      (bin/exe).write_env_script(
        libexec/"bin"/exe,
        SONGSHU_BUNDLED_SKILLS: pkgshare/"skills",
        SONGSHU_OPTIONAL_SKILLS: pkgshare/"optional-skills",
        SONGSHU_MANAGED: "homebrew",
        HERMES_BUNDLED_SKILLS: pkgshare/"skills",
        HERMES_OPTIONAL_SKILLS: pkgshare/"optional-skills",
        HERMES_MANAGED: "homebrew"
      )
    end
  end

  test do
    assert_match "Songshu v#{version}", shell_output("#{bin}/songshu version")

    managed = shell_output("#{bin}/songshu update 2>&1")
    assert_match "managed by Homebrew", managed
    assert_match "brew upgrade songshu", managed
  end
end
