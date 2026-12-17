package trer_backend;

import org.junit.jupiter.api.Test;
import org.springframework.modulith.core.ApplicationModules;

class ModularityTests {

	@Test
	void verifiesApplicationModuleBoundaries() {
		ApplicationModules.of(TrerBackendApplication.class).verify();
	}
}
