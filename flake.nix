{
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      pkgs = nixpkgs.legacyPackages.x86_64-linux;
      py = pkgs.python313;
      # build chipwhisperer 7.0.0 ourselves since NixOS version is like 6.1
      cw = py.pkgs.chipwhisperer.overridePythonAttrs (old: {
        version = "7.0.0";
        src = pkgs.fetchFromGitHub {
          owner = "newaetech";
          repo = "chipwhisperer";
          tag = "v7.0.0";
          hash = "sha256-R4var2rr4+p2r3DsnwEXGB8YioXusZxPnF2r2YG/KQo=";
        };
        postPatch = "";   # avoid NixOS from rewriting the old version postPatch
        doCheck = false;
        env.SETUPTOOLS_SCM_PRETEND_VERSION = "7.0.0";
      });
    in {
      devShells.x86_64-linux.default = pkgs.mkShell {
        packages = [
          (py.withPackages (ps: [ cw ps.holoviews ps.bokeh ]))
          pkgs.gcc-arm-embedded
          pkgs.gnumake
        ];
      };
    };
}
